#!/usr/bin/env python3
"""把 tvbox.json 里的运行时资源地址从上游 qist/tvbox 改成自己的 fork。

为什么要单独一步：tvbox.json 里的 `jar` / `spider`（fan.txt）是播放器运行时真去下载的
解析器，`api` 里那些 .js 是远程解析脚本。build_tvbox.py 按上游仓库地址生成它们，
上游哪天删库、改名、换分支，订阅里的站就全起不来。这里统一改指向本账号的 fork，
上游没了也照样能拉。

两条线路分开：小文本（js / list.txt / radio.txt）走 gh-proxy.com；大二进制（jar / fan.txt）走 ghproxy.net
——实测 gh-proxy.com 拉 1.77MB 的 jar 只有 9-12KB/s，播放器会超时下不完。
重复跑没有副作用：已经是自己 fork 的地址不会再被改写。
"""
import json
import re
import sys

OUT = "tvbox.json"
SNAP = ".github/4k_snapshot.json"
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


def walk(obj, mime):
    """ext 可能是字符串、也可能是 {"site":[...]} 这种嵌套结构，逐层改写 qist 的地址。"""
    if isinstance(obj, str):
        nv = fix(obj)
        return (nv, mime + 1) if nv != obj else (obj, mime)
    if isinstance(obj, list):
        out = []
        for v in obj:
            nv, mime = walk(v, mime)
            out.append(nv)
        return out, mime
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            nv, mime = walk(v, mime)
            out[k] = nv
        return out, mime
    return obj, mime


def _insert_front(sites, out):
    """跟 build_tvbox.py 一样：插在首页 indexs=1 的置顶站之后。"""
    i = 0
    for s in sites:
        try:
            top = int(s.get("indexs") or 0) == 1
        except (TypeError, ValueError):
            top = False
        if not top:
            break
        i += 1
    return sites[:i] + out + sites[i:]


def keep_4k(cfg):
    """4K 层的双保险。

    上游 4K 源清单（niubihu1/tvbox）拉不到时，build_tvbox.py 会按设计“本次跳过”，
    结果是当天的 tvbox.json 里 4K 站整片消失。这里用上一次成功构建的快照补回来：
    站点定义（api/ext）本来就是站方本体，留着就能继续播。
    """
    k4 = [s for s in cfg.get("sites", []) if s.get("jar")]
    if k4:
        with open(SNAP, "w", encoding="utf-8") as f:
            json.dump(k4, f, ensure_ascii=False, indent=2)
            f.write("\n")
        return cfg, len(k4), 0
    try:
        with open(SNAP, encoding="utf-8") as f:
            snap = json.load(f)
    except Exception:
        return cfg, 0, 0
    snap = [s for s in snap if isinstance(s, dict) and s.get("name")]
    if not snap:
        return cfg, 0, 0
    names = {s.get("name") for s in cfg.get("sites", [])}
    back = [s for s in snap if s.get("name") not in names]
    cfg["sites"] = _insert_front(cfg.get("sites", []), back)
    print("[warn] 本次没生成 4K 站，已用快照补回 %d 个" % len(back))
    return cfg, 0, len(back)


def main():
    try:
        with open(OUT, encoding="utf-8") as f:
            cfg = json.load(f)
    except FileNotFoundError:
        print("[warn] 没找到 %s，跳过" % OUT)
        return 0

    n_spider = n_jar = n_js = n_ext = n_live = 0
    old = cfg.get("spider") or ""
    cfg["spider"] = fix(old)
    if cfg["spider"] != old:
        n_spider = 1

    for s in cfg.get("sites", []):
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

    # 直播列表（list.txt / radio.txt）也是运行时才拉的上游文件，一起改
    if cfg.get("lives") is not None:
        cfg["lives"], n_live = walk(cfg["lives"], 0)

    cfg, n_kept, n_back = keep_4k(cfg)

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")

    print("运行时资源改指 %s：spider %d 条，站点级 jar %d 条，远程 js %d 条，ext 内 %d 处，直播 %d 条"
          % (MINE, n_spider, n_jar, n_js, n_ext, n_live))
    print("4K 层：快照 %d 个站，本次补回 %d 个" % (n_kept or n_back, n_back))
    return 0


if __name__ == "__main__":
    sys.exit(main())
