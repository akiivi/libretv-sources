#!/usr/bin/env python3
"""发布前最后一道闸：改写运行时资源 + 4K 层不丢站 + 数量守门 + 搜索降噪。

做四件事：
1. 把 `jar` / `spider`(fan.txt) / 远程 `js` / 直播列表里的上游地址（qist/tvbox）
   全部改指本账号的 fork（akiivi/tvbox），上游删库、改名都不影响已发出去的订阅。
   小文本走 gh-proxy.com，大二进制走 ghproxy.net（gh-proxy.com 拉 1.77MB 的 jar 只有
   9-12KB/s，播放器会超时）。
2. 4K 层永远不丢站：按 `.github/4k_sources.json` 的 pick 名单核对，缺哪个就从
   `.github/4k_snapshot.json` 补回哪个（不是“整层清零才补”，少一个也补）。
3. 4K 层位置：`4k_first=true` 时整块顶到站点列表最前。
4. 数量守门 + 搜索降噪：总站数低于 `min_sites`、或 4K 站少于 `min_4k`，直接退出码 1，
   后面的“提交变更”步骤不会跑 —— 线上保持上一版，这就是自动回滚。
   名字命中 `quiet_keywords` 的站设 searchable=0（站还在、能点开，只是不进全局搜索）。

配置在 `.github/publish.json`，改配置等于改线上行为，下一次构建生效。
重复跑没有副作用。
"""
import json
import re
import sys

OUT = "tvbox.json"
SNAP = ".github/4k_snapshot.json"
CFG4K = ".github/4k_sources.json"
PUBLISH = ".github/publish.json"

MINE = "akiivi/tvbox"          # 自己的 fork
BRANCH = "master"
UPSTREAM = ("qist", "tvbox")   # 只改写这个上游，别人的直连地址一概不碰

TEXT_HOST = "https://gh-proxy.com/"
BIN_HOST = "https://ghproxy.net/"
PROXIES = (
    "https://gh-proxy.com/",
    "https://gh-proxy.net/",
    "https://gh-proxy.org/",
    "https://ghproxy.net/",
    "https://ghfast.top/",
    "https://github.moeyy.xyz/",
)
RAW = "raw.githubusercontent.com/"

PATH_RE = re.compile(r"^" + re.escape(RAW) + r"([^/]+)/([^/]+)/([^/]+)/(.+)$")

DEFAULT_PUBLISH = {
    "min_sites": 60,
    "min_4k": 11,
    "4k_first": True,
    "quiet_keywords": [],
}


def _strip_proxy(url):
    """把加速前缀剥掉，返回 raw.githubusercontent.com/... 形式的路径；剥不掉返回 None。"""
    if url.startswith("https://" + RAW) or url.startswith("http://" + RAW):
        return url.split(RAW, 1)[1]
    for p in PROXIES:
        if url.startswith(p):
            rest = url[len(p):]
            if rest.startswith("https://"):
                rest = rest[8:]
            elif rest.startswith("http://"):
                rest = rest[7:]
            return rest
    return None


def fix(url):
    if not isinstance(url, str) or "raw" not in url:
        return url
    if MINE in url:                     # 已经指过自己的 fork，保持不动
        return url
    rest = _strip_proxy(url)
    if not rest:
        return url
    m = PATH_RE.match(rest)
    if not m:
        return url
    owner, repo, _branch, path = m.groups()
    if (owner, repo) != UPSTREAM:       # 不是上游仓库的地址就不动
        return url
    md5 = ""
    if ";md5;" in path:
        path, _, md5 = path.partition(";md5;")
    bin_file = path.startswith("jar/") or "/jar/" in path
    host = BIN_HOST if bin_file else TEXT_HOST
    out = "%shttps://raw.githubusercontent.com/%s/%s/%s" % (host, MINE, BRANCH, path)
    return out + (";md5;" + md5 if md5 else "")


def walk(obj, count):
    """ext 可能是字符串、也可能是 {"site":[...]} 这种嵌套结构，逐层改写上游地址。"""
    if isinstance(obj, str):
        nv = fix(obj)
        return (nv, count + 1) if nv != obj else (obj, count)
    if isinstance(obj, list):
        out = []
        for v in obj:
            nv, count = walk(v, count)
            out.append(nv)
        return out, count
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            nv, count = walk(v, count)
            out[k] = nv
        return out, count
    return obj, count


def load_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def pick_list():
    cfg = load_json(CFG4K, {}) or {}
    return [n for n in (cfg.get("pick") or []) if n]


def publish_cfg():
    cfg = dict(DEFAULT_PUBLISH)
    cfg.update(load_json(PUBLISH, {}) or {})
    return cfg


def settle_4k(sites, pick, pc):
    """把 4K 层按 pick 顺序整理好：缺的从快照补回，整块放到指定位置。

    返回 (sites, restored_names, block)。快照永远按 pick 存，不会越攒越多，
    改了 pick 就能干净地删站。
    """
    if not pick:
        return sites, [], []

    cur = {}
    others = []
    dropped = []
    for s in sites:
        name = s.get("name")
        if s.get("jar"):
            # 挂 jar 的就是 4K 层成员，pick 是唯一权威：pick 里没有的一律不放行，
            # 这样以后想把某个 4K 站停掉，只要从 pick 删掉它就行。
            if name in pick:
                cur.setdefault(name, s)  # pick 里重复写只留第一条
            else:
                dropped.append(name)
        else:
            others.append(s)
    if dropped:
        print("4K 层：pick 里已删除，不再发布：%s" % "、".join(dropped))

    snap = {}
    for s in load_json(SNAP, []) or []:
        if isinstance(s, dict) and s.get("name") in pick:
            snap.setdefault(s.get("name"), s)

    block, restored = [], []
    for name in pick:
        s = cur.get(name) or snap.get(name)
        if not s:
            continue
        if name not in cur:
            restored.append(name)
        block.append(s)

    if pc.get("4k_first", True):
        merged = block + others          # 4K 整块顶到最前
    else:
        i = 0
        for s in others:
            try:
                top = int(s.get("indexs") or 0) == 1
            except (TypeError, ValueError):
                top = False
            if not top:
                break
            i += 1
        merged = others[:i] + block + others[i:]

    return merged, restored, block


def quiet_sites(sites, kws, keep_names):
    """把非电影向的站移出全局搜索：站还在、能点开，只是搜不到。"""
    hit = []
    if not kws:
        return hit
    for s in sites:
        name = s.get("name") or ""
        if name in keep_names:
            continue
        if not any(k and k in name for k in kws):
            continue
        if s.get("searchable") == 0 and s.get("quickSearch") == 0:
            continue
        s["searchable"] = 0
        s["quickSearch"] = 0
        hit.append(name)
    return hit


def main():
    cfg = load_json(OUT)
    if cfg is None:
        print("[warn] 没找到可解析的 %s，本次不发布" % OUT)
        return 1

    pc = publish_cfg()
    pick = pick_list()
    sites = cfg.get("sites", [])

    # ---- 1. 运行时资源改指自己的 fork ----
    n_spider = n_jar = n_js = n_ext = n_live = 0
    old = cfg.get("spider") or ""
    cfg["spider"] = fix(old)
    if cfg["spider"] != old:
        n_spider = 1

    for s in sites:
        for k in ("jar", "spider", "api"):
            v = s.get(k)
            if not isinstance(v, str):
                continue
            nv = fix(v)
            if nv != v:
                if k == "jar":
                    n_jar += 1
                elif k == "api":
                    n_js += 1
                s[k] = nv
        if s.get("ext") is not None:
            s["ext"], n_ext = walk(s["ext"], n_ext)

    if cfg.get("lives") is not None:
        cfg["lives"], n_live = walk(cfg["lives"], 0)

    # ---- 2. 4K 层：一个都不能少 + 排到最前 ----
    sites, restored, block = settle_4k(sites, pick, pc)
    cfg["sites"] = sites

    # ---- 3. 搜索降噪 ----
    quieted = quiet_sites(sites, pc.get("quiet_keywords") or [], set(pick))

    # ---- 4. 数量守门：不合格就退出，让工作流失败，线上保上一版 ----
    bad = []
    if len(sites) < int(pc.get("min_sites") or 0):
        bad.append("站点总数 %d < 下限 %d" % (len(sites), pc.get("min_sites")))
    if pick and len(block) < int(pc.get("min_4k") or 0):
        bad.append("4K 站 %d < 下限 %d（快照也没得补）" % (len(block), pc.get("min_4k")))
    if bad:
        print("[FATAL] 构建产物不合格，拒绝发布（线上保持上一版）：" + "；".join(bad))
        return 1

    # ---- 5. 落盘：快照 + 配置 ----
    if block:
        with open(SNAP, "w", encoding="utf-8") as f:
            json.dump(block, f, ensure_ascii=False, indent=2)
            f.write("\n")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

    print("运行时资源改指 %s：spider %d 条，站点级 jar %d 条，远程 js %d 条，ext 内 %d 处，直播 %d 条"
          % (MINE, n_spider, n_jar, n_js, n_ext, n_live))
    print("4K 层：%d/%d 站就位%s" % (len(block), len(pick),
                                  ("，本日从快照补回：" + "、".join(restored)) if restored else "，无缺失"))
    if quieted:
        print("搜索降噪：%d 站不进全局搜索（%s%s）" % (
            len(quieted), "、".join(quieted[:6]), "…" if len(quieted) > 6 else ""))
    print("站点 %d 个 / 直播 %d 条" % (len(sites), len(cfg.get("lives") or [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
