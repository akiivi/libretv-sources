#!/usr/bin/env python3
"""把上游 TVBox 配置镜像成本仓库的 tvbox.json。

为什么需要这一步：TVBox 配置里大量用 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径，
直接拷过来会全部指向本仓库而 404。这里把相对路径重写成上游的结对地址（走 gh-proxy），
并对中文文件名做百分号编码（不编码 gh-proxy 会返回 400）。

源站更新后重跑本脚本即可同步，不用手工维护。
"""
import json, sys, urllib.parse, urllib.request

UPSTREAMS = [
    ("qist/tvbox", "master", "0821.json"),
]
PROXY = "https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/{branch}/{path}"
OUT = "tvbox.json"
UA = "Mozilla/5.0 (compatible; tvbox-mirror/1.0)"
SAFE = "/-_.~!$&'()*+,;=:@"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "ignore")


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
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    print(f"写出 {OUT}: {len(merged)} 站点 / {len(lives)} 直播源")
    return 0


if __name__ == "__main__":
    sys.exit(main())
