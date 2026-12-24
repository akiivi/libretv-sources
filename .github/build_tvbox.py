#!/usr/bin/env python3
"""把上游 TVBox 配置镜像成本仓库的 tvbox.json。

为什么需要这一步：TVBox 配置里大量用 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径，
直接拷过来会全部指向本仓库而 404。这里把相对路径重写成上游的结对地址（走 gh-proxy），
并对中文文件名做百分号编码（不编码 gh-proxy 会返回 400）。

源站更新后重跑本脚本即可同步，不用手工维护。

额外：镜像完成后先按 .github/tvbox_filter.json 做过滤——
  1) 名字/接口命中广告·赌博关键词的站点直接剔除（澳门娱乐城之类的坑）；
  2) ban_types 里的类型整体关闭（默认 0/1，即采集类 CMS 源，卡顿与片头广告的主因）；
  3) 如果放开了采集类，则逐个测活，超时或返回空列表的自动剔除。
再按 .github/fast_sources.json 补“快线”：手工挑过的采集源，每次重建都实测延迟，慢的不进。
最后按 .github/4k_sources.json 补“4K 层”：4K 网盘/蓝光站，每条挂站点级 jar（不动全局 spider），
类名先跟目标 jar 核对一遍，对不上的不进。过滤结果打印到日志，方便回看当天剔了什么。
"""
import json, sys, time, urllib.parse, urllib.request

UPSTREAMS = [
    ("qist/tvbox", "master", "0821.json"),
]
PROXY = "https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/{branch}/{path}"
OUT = "tvbox.json"
RULES = ".github/tvbox_filter.json"
FAST = ".github/fast_sources.json"
FOURK = ".github/4k_sources.json"
UA = "Mozilla/5.0 (compatible; tvbox-mirror/1.0)"
SAFE = "/-_.~!$&'()*+,;=:@"


def fetch(url, timeout=30, retries=3):
    last = None
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:            # 上游或代理偶发超时，重试
            last = e
            if i + 1 < retries:
                time.sleep(2)
    raise last


def enc(p):
    return urllib.parse.quote(p, safe=SAFE)


def norm_remote(url):
    """只换代理前缀，不碰路径；中文只编码路径部分，域名不动（域名编码会让播放器解析失败）。"""
    if not isinstance(url, str):
        return url
    for bad in ("https://github.moeyy.xyz/", "https://ghp.ci/", "https://ghproxy.net/"):
        if url.startswith(bad):
            rest = url[len(bad):]
            if rest.startswith("https://"):
                rest = rest[8:]
            elif rest.startswith("http://"):
                rest = rest[7:]
            url = "https://gh-proxy.com/https://" + rest
            break
    if not url.startswith(("http://", "https://")):
        return url
    parts = urllib.parse.urlsplit(url)

    def pure_ascii(t):
        return "".join(c if ord(c) < 128 else urllib.parse.quote(c) for c in t)

    netloc = parts.netloc
    return urllib.parse.urlunsplit((parts.scheme, netloc, pure_ascii(parts.path),
                                    pure_ascii(parts.query), pure_ascii(parts.fragment)))


def build(repo, branch, path):
    base = PROXY.format(repo=repo, branch=branch, path="")
    cfg = json.loads(fetch(base + path))

    def absify(v):
        return base + enc(v[2:]) if isinstance(v, str) and v.startswith("./") else v

    sp = cfg.get("spider", "")
    if sp.startswith("./"):
        p, _, md5 = sp[2:].partition(";md5;")
        cfg["spider"] = base + enc(p) + (";md5;" + md5 if md5 else "")

    for s in cfg.get("sites", []):
        for k in ("api", "ext", "logo", "jar", "spider"):
            if k in s:
                s[k] = absify(s[k])
        if isinstance(s.get("type"), str) and s["type"].isdigit():
            s["type"] = int(s["type"])
        for k in ("api", "ext"):
            v = s.get(k)
            if isinstance(v, str) and not v.startswith(("http", "csp_")) and any(ord(c) > 127 for c in v):
                s[k] = enc(v)

    for l in cfg.get("lives", []):
        for k in ("url", "epg", "logo"):
            if k in l:
                l[k] = absify(l[k])
        if isinstance(l.get("url"), str):
            l["url"] = norm_remote(l["url"])
    for s in cfg.get("sites", []):
        for k in ("api", "ext", "logo"):
            if isinstance(s.get(k), str):
                s[k] = norm_remote(s[k])
    return cfg


# ---------------- 过滤 ----------------

def load_rules():
    try:
        with open(RULES, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"[warn] 没找到 {RULES}，本次不做过滤")
        return {}


def site_type(s):
    try:
        return int(s.get("type", 3))
    except (TypeError, ValueError):
        return 3


def name_hit(s, rules):
    """名字或接口里带广告/赌博关键词 → 返回命中的词。"""
    hay = "%s %s" % (s.get("name") or "", s.get("api") or "")
    for kw in rules.get("ban_name_keywords", []):
        if kw and kw in hay:
            return kw
    return None


def cms_probe(s, cfg):
    """给 type 0/1 的采集源发一次搜索请求，返回 (ok, 说明, 耗时ms)。"""
    api = s.get("api") or ""
    if not api.startswith(("http://", "https://")):
        return True, "非 http 接口，跳过", 0
    parts = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
         if k != "ac"]
    q += [("ac", "videolist"), ("wd", cfg.get("keyword", "综艺"))]
    url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path,
                                   urllib.parse.urlencode(q), ""))
    t0 = time.time()
    try:
        body = fetch(url, timeout=cfg.get("timeout", 8), retries=1)
    except Exception as e:
        return False, "请求失败(%s)" % type(e).__name__, 0
    ms = int((time.time() - t0) * 1000)
    if not body.strip():
        return False, "返回空", ms
    has = ('"list"' in body) or ("<list" in body) or ("<video" in body)
    if not has or '"list":[]' in body.replace(" ", ""):
        return False, "%dms 但没解析出列表" % ms, ms
    return True, "%dms 正常" % ms, ms


def load_fast():
    try:
        with open(FAST, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def add_fast_pool(sites, rules, fast_cfg):
    """把手工挑过的“快线”补进配置；每次重建都实测，慢的、挂的当场不进。

    max_ms 是延迟门槛：只有在这一轮实测里跑进门槛的源才会写进 tvbox.json，
    所以电视上不会出现“昨天快今天卡”的残留。
    """
    fast = load_fast()
    if not fast or not fast.get("enabled", True):
        return sites, []
    max_ms = int(fast.get("max_ms", 2000))
    check = fast.get("check") or {"timeout": 8, "keyword": "综艺"}
    have = {(s.get("api") or "").rstrip("/") for s in sites}
    names = {s.get("name") for s in sites}
    out, skipped = [], []
    for e in fast.get("sites", []):
        api = (e.get("api") or "").rstrip("/")
        if not api or api in have or e.get("name") in names:
            continue
        if name_hit(e, rules):
            skipped.append((e.get("name"), "命中广告关键词"))
            continue
        ok, why, ms = cms_probe(e, check)
        if not ok:
            skipped.append((e.get("name"), why))
            continue
        if ms > max_ms:
            skipped.append((e.get("name"), "%dms 超过门槛 %dms" % (ms, max_ms)))
            continue
        s = dict(e)
        s.setdefault("type", 1)
        s.setdefault("searchable", 1)
        s.setdefault("timeout", 10)
        out.append(s)
        have.add(api)
        names.add(s.get("name"))
        print("  快线 + %-16s %s" % (s.get("name"), why))
    for n, why in skipped:
        print("  快线 - %-16s (%s)" % (n, why))
    return sites + out, skipped


def load_4k():
    try:
        with open(FOURK, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def jar_allowlist(cfg4k):
    """这个 jar 里到底有哪些 csp_ 类？不猜、不硬编码。

    办法：拉 qist 自家那几份配置，只认 spider 里 md5 与目标 jar 完全相同的，
    把其中真正在用的 csp_ 类名当白名单——这类名能跑，就说明类在 jar 里。
    qist 哪天换 jar、改类名，白名单自动跟着变，不会留下一堆 ClassNotFound。
    """
    md5 = ((cfg4k.get("jar") or {}).get("md5") or "").lower()
    allow = set()
    for url in cfg4k.get("allowlist_from") or []:
        try:
            c = json.loads(fetch(url, timeout=20, retries=2))
        except Exception as e:
            print("  [warn] 4K 类清单拉取失败 %s (%s)" % (url, type(e).__name__))
            continue
        if md5 and md5 not in (c.get("spider") or "").lower():
            print("  [warn] 4K 类清单 %s 指向的不是目标 jar，跳过" % url)
            continue
        for s in c.get("sites", []):
            api = s.get("api") or ""
            if api.startswith("csp_"):
                allow.add(api)
    return allow


def add_4k_pool(sites, rules, cfg4k):
    """把 4K 站插进首页；每条挂站点级 jar，全局 spider 一点不动。

    FongMi 的 Site.objectFrom 是 `if(site.jar.isEmpty()) site.jar = spider`，
    所以写了 jar 的站走自己的 jar，没写的老站还是走 fan.txt，两套内核并存。
    宁缺毋滥：类名对不上、名字命中广告词、和已有站重复的，一律不进。
    """
    if not cfg4k or not cfg4k.get("enabled", True):
        return sites, []
    jar = cfg4k.get("jar") or {}
    jurl, jmd5 = jar.get("url") or "", jar.get("md5") or ""
    if not jurl:
        print("  [warn] 4K 层没配 jar，本次跳过")
        return sites, []
    allow = jar_allowlist(cfg4k)
    if not allow:
        print("  [warn] 拿不到 4K 类清单，本次跳过（宁可少加，也不加出一堆死站）")
        return sites, []
    src = cfg4k.get("source") or ""
    if not src:
        print("  [warn] 4K 层没配 source，本次跳过")
        return sites, []
    try:
        src_cfg = json.loads(fetch(src, timeout=25, retries=2))
    except Exception as e:
        print("  [warn] 4K 源清单拉取失败(%s)，本次跳过；原有站点不受影响" % type(e).__name__)
        return sites, []
    by_name = {s.get("name"): s for s in src_cfg.get("sites", [])}
    jar_str = jurl + (";md5;" + jmd5 if jmd5 else "")
    # 去重只按 key/名字：同一个类能撑很多个站（PanWebShare 一个类带 20 多个网盘站），
    # 用 api 去重会把这些全砍掉，那是错的。
    have_key = {s.get("key") or s.get("name") for s in sites}
    have_name = {s.get("name") for s in sites}
    have_sig = {(s.get("api"), str(s.get("ext"))) for s in sites}
    out, skipped = [], []
    for name in cfg4k.get("pick") or []:
        e = by_name.get(name)
        if not e:
            skipped.append((name, "上游清单里已经没有这个站"))
            continue
        api = e.get("api") or ""
        key = e.get("key") or name
        if api not in allow:
            skipped.append((name, "类 %s 不在该 jar 内" % api))
            continue
        if key in have_key or name in have_name or (api, str(e.get("ext"))) in have_sig:
            skipped.append((name, "和已有站重复"))
            continue
        kw = name_hit(e, rules)
        if kw:
            skipped.append((name, "命中广告关键词:%s" % kw))
            continue
        s = dict(e)
        s["name"] = name
        s["jar"] = jar_str
        s.setdefault("type", 3)
        s.setdefault("searchable", 1)
        s.setdefault("quickSearch", 1)
        s.setdefault("timeout", 10)
        out.append(s)
        have_key.add(key)
        have_name.add(name)
        have_sig.add((api, str(e.get("ext"))))

    if out:
        if (cfg4k.get("position") or "front").lower() == "front":
            # 首页 indexs=1 的置顶站留在最前，4K 层紧跟其后
            i = 0
            for s in sites:
                try:
                    top = int(s.get("indexs") or 0) == 1
                except (TypeError, ValueError):
                    top = False
                if not top:
                    break
                i += 1
            sites = sites[:i] + out + sites[i:]
        else:
            sites = sites + out

    print("4K 层：+%d 站（该 jar 可用类 %d 个）" % (len(out), len(allow)))
    for n, why in skipped:
        print("  4K - %-16s (%s)" % (n, why))
    return sites, skipped


def filter_cfg(cfg, rules):
    sites = cfg.get("sites", [])
    kept, dropped = [], []
    n_lives_in = len(cfg.get("lives", []))

    cms_cfg = rules.get("cms_check") or {}
    check_on = bool(cms_cfg.get("enabled"))
    ban_keys = set(rules.get("ban_keys") or [])
    ban_types = set(int(t) for t in (rules.get("ban_types") or []))

    # 先做关键词与黑名单过滤，再对留下的采集源测活
    survivors = []
    for s in sites:
        kw = name_hit(s, rules)
        if kw:
            dropped.append((s.get("name"), "广告/赌博关键词:%s" % kw))
            continue
        key = s.get("key") or s.get("name")
        if key in ban_keys or s.get("name") in ban_keys:
            dropped.append((key, "手动拉黑"))
            continue
        if ban_types and site_type(s) in ban_types:
            t = site_type(s)
            dropped.append((s.get("name"), "采集类站点(type %d)已整体关闭" % t))
            continue
        if check_on and site_type(s) in (0, 1):
            ok, why, _ms = cms_probe(s, cms_cfg)
            if not ok:
                dropped.append((s.get("name"), "采集源测活失败:%s" % why))
                continue
            print("  采集源 %-14s %s" % (s.get("name"), why))
        survivors.append(s)

    cfg["sites"] = survivors
    # 补快线（保持过滤后的顺序：上游源在前，快线在后）
    cfg["sites"], _fast_skipped = add_fast_pool(cfg["sites"], rules, cms_cfg)
    # 4K 层放在最后一步：此时站点已去重、已过滤，插入时再做一次严格核对
    cfg["sites"], _k4_skipped = add_4k_pool(cfg["sites"], rules, load_4k())
    kept = cfg["sites"]

    live_kws = rules.get("live_ban_keywords") or []
    lives, ldrop = [], []
    for l in cfg.get("lives", []):
        hay = "%s %s" % (l.get("name") or "", l.get("url") or "")
        kw = next((k for k in live_kws if k and k in hay), None)
        if kw:
            ldrop.append((l.get("name"), kw))
            continue
        lives.append(l)
    cfg["lives"] = lives

    print("过滤：站点 %d → %d，直播源 %d → %d" % (len(sites), len(kept), n_lives_in, len(lives)))
    for n, r in dropped:
        print("  - 剔除站点 %-16s (%s)" % (n, r))
    for n, r in ldrop:
        print("  - 剔除直播 %-16s (关键词:%s)" % (n, r))
    return cfg


def main():
    merged, seen = [], set()
    lives, live_seen = [], set()
    spider = None
    for repo, branch, path in UPSTREAMS:
        cfg = build(repo, branch, path)
        if spider is None:
            spider = cfg.get("spider", "")
        for s in cfg.get("sites", []):
            key = s.get("key") or s.get("name")
            if key in seen:
                continue
            seen.add(key)
            merged.append(s)
        for l in cfg.get("lives", []):
            if l.get("name") in live_seen:
                continue
            live_seen.add(l.get("name"))
            lives.append(l)

    out = {"sites": merged, "lives": lives, "spider": spider}
    out = filter_cfg(out, load_rules())

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"写出 {OUT}: {len(out['sites'])} 站点 / {len(out['lives'])} 直播源")
    return 0


if __name__ == "__main__":
    sys.exit(main())
