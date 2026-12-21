#!/usr/bin/env python3
"""把上游 TVBox 配置镜像成本仓库的 tvbox.json。

为什么需要这一步：TVBox 配置里大量用 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径，
直接拷过来会全部指向本仓库而 404。这里把相对路径重写成上游的结对地址（走 gh-proxy），
并对中文文件名做百分号编码（不编码 gh-proxy 会返回 400）。

源站更新后重跑本脚本即可同步，不用手工维护。

额外：镜像完成后按 .github/tvbox_filter.json 做过滤——
  1) 名字/接口命中广告·赌博关键词的站点直接剔除（澳门娱乐城之类的坑）；
  2) ban_types 里的类型整体关闭（默认 0/1，即采集类 CMS 源，卡顿与片头广告的主因）；
  3) 如果放开了采集类，则逐个测活，超时或返回空列表的自动剔除。
过滤结果打印到日志，方便回看当天剔了什么。
"""
import json, sys, time, urllib.parse, urllib.request

UPSTREAMS = [
    ("qist/tvbox", "master", "0821.json"),
]
PROXY = "https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/{branch}/{path}"
OUT = "tvbox.json"
RULES = ".github/tvbox_filter.json"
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
    """给 type 0/1 的采集源发一次搜索请求，返回 (ok, 说明)。"""
    api = s.get("api") or ""
    if not api.startswith(("http://", "https://")):
        return True, "非 http 接口，跳过"
    parts = urllib.parse.urlsplit(api)
    q = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True)
         if k != "ac"]
    q += [("ac", "videolist"), ("wd", cfg.get("keyword", "综艺"))]
    url = urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path,
                                   urllib.parse.urlencode(q), ""))
    t0 = time.time()
    try:
        body = fetch(url, timeout=cfg.get("timeout", 8))
    except Exception as e:
        return False, "请求失败(%s)" % type(e).__name__
    ms = int((time.time() - t0) * 1000)
    if not body.strip():
        return False, "返回空"
    has = ('"list"' in body) or ("<list" in body) or ("<video" in body)
    if not has:
        return False, "%dms 但没解析出列表" % ms
    return True, "%dms 正常" % ms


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
            ok, why = cms_probe(s, cms_cfg)
            if not ok:
                dropped.append((s.get("name"), "采集源测活失败:%s" % why))
                continue
            print("  采集源 %-14s %s" % (s.get("name"), why))
        survivors.append(s)

    cfg["sites"] = survivors
    kept = survivors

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
