#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自建直播清单：把社区每天体检的 m3u 转成 TVBox 最好吃的 txt，自己存一份。

为什么要有这一步（2026-12-28 实测定论）：
  live.fanmingming.com 和 tv.iill.top 这两个直播域名在国内已经被 DNS 污染
  —— 解析出来是 Facebook 的 IPv6 段（2a03:2880:...:face:b00c），壳子拉列表
  必然“取得失败”。换成 GitHub raw + gh-proxy 就通（实测 200）。
  另外上游的 ipv4.m3u 已经下线，现在叫 index.m3u（94 条）和 itv.m3u（189 条）。

所以这里每天：
  1. 从 gh-proxy 拉 index.m3u + itv.m3u；
  2. 解析成 txt（CCTV / 卫视 / 精品 三组，CCTV 频道名统一成 CCTV1..N）；
  3. 写 live.txt 存进本仓，壳子直接吃 txt，不依赖任何被污染的域名；
  4. 顺手把配置里指向被污染域名的那几条直播源换成自己的 live.txt / 代理地址。

守门：两个 m3u 都拉不到就整步跳过，不写 live.txt、不动配置。
"""
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "live.txt"

PROXY = "https://gh-proxy.com/"
RAW_FMM = "https://raw.githubusercontent.com/fanmingming/live/main/tv/m3u/"
SRC = [PROXY + RAW_FMM + "index.m3u", PROXY + RAW_FMM + "itv.m3u"]

LIVE_NAME = "奶牛直播•每日体检"
LIVE_URL = PROXY + "https://raw.githubusercontent.com/akiivi/libretv-sources/main/live.txt"
IPV6_URL = PROXY + RAW_FMM + "ipv6.m3u"
LOGO = PROXY + "https://raw.githubusercontent.com/fanmingming/live/main/tv/{name}.png"
EPG = "http://epg.cdn.loc.cc/?ch={name}&date={date}"

FILES = ("tvbox.json", "newtv.json", "4k.json", "lite.json", "movie.json")
UA = {"User-Agent": "okhttp/3.15"}


def get(url):
    r = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=35)
    return r.read().decode("utf-8", "ignore")


def parse(text):
    """解析 m3u：返回 [(频道名, 地址, group-title)]。"""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF"):
            g = re.search(r'group-title="([^"]*)"', lines[i])
            url = lines[i + 1] if i + 1 < len(lines) and not lines[i + 1].startswith("#") else ""
            if url.startswith("http"):
                out.append((lines[i].rsplit(",", 1)[-1].strip(), url, g.group(1) if g else ""))
            i += 2
        else:
            i += 1
    return out


def norm(name):
    """CCTV-1 综合 / CCTV 1 50 FPS 统一成 CCTV1；其它保留原名。"""
    m = re.match(r'CCTV[\s\-_]?(\d+)', name, re.I)
    return ("CCTV" + m.group(1)) if m else name


def group_of(name, g):
    n = norm(name)
    if n.startswith("CCTV"):
        return "CCTV"
    if "卫视" in g or "卫视" in name:
        return "卫视"
    return "精品"


def build_txt():
    rows, seen = [], set()
    for u in SRC:
        try:
            got = parse(get(u))
            print("  拉取 %s → %d 条" % (u.rsplit("/", 1)[-1], len(got)))
            for nm, url, g in got:
                n = norm(nm)
                if (n, url) in seen:
                    continue
                seen.add((n, url))
                rows.append((n, url, group_of(nm, g)))
        except Exception as e:
            print("  [warn] %s 拉不到（%s）" % (u.rsplit("/", 1)[-1], type(e).__name__))
    if not any(r[2] == "CCTV" for r in rows):
        print("✗ 央视一条都没拿到，本次不写 live.txt")
        return 0

    order = {"CCTV": 0, "卫视": 1, "精品": 2}

    def sort_key(r):
        m = re.match(r'CCTV(\d+)$', r[0])
        return (order[r[2]], int(m.group(1)) if m else 99, r[0])

    rows.sort(key=sort_key)
    lines, last = [], None
    for n, u, g in rows:
        if g != last:
            lines.append(g + ",#genre#")
            last = g
        lines.append(n + "," + u)
    txt = "\n".join(lines) + "\n"
    if len(rows) < 30:
        print("✗ 只有 %d 条，太少，不写" % len(rows))
        return 0
    OUT.write_text(txt, encoding="utf-8")
    print("✓ live.txt：%d 条（央视 %d）%d 字节"
          % (len(rows), sum(1 for r in rows if r[2] == "CCTV"), len(txt)))
    return len(rows)


def fix_lives(cfg):
    """把指向被污染域名的直播源换成自己的；没有就补一条。"""
    lives = cfg.get("lives")
    if not isinstance(lives, list) or not lives:
        return 0
    n, hit = 0, False
    for x in lives:
        name = str(x.get("name", ""))
        if name in ("范明明•ipv4", LIVE_NAME):
            x.update({"type": 0, "url": LIVE_URL, "playerType": 2, "epg": EPG, "logo": LOGO})
            x["name"] = LIVE_NAME
            hit = True
            n += 1
        elif name == "范明明•ipv6":
            if "live.fanmingming" in str(x.get("url", "")):
                x["url"] = IPV6_URL
                n += 1
            if "live.fanmingming" in str(x.get("logo", "")):
                x["logo"] = LOGO
    if not hit:
        lives.insert(1, {"name": LIVE_NAME, "type": 0, "url": LIVE_URL,
                         "playerType": 2, "epg": EPG, "logo": LOGO})
        n += 1
    return n


def main():
    if not build_txt():
        return 0
    for f in FILES:
        p = ROOT / f
        if not p.exists():
            continue
        try:
            cfg = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            print("  [skip] %s 不是合法 JSON" % f)
            continue
        n = fix_lives(cfg)
        if n:
            p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            print("✓ %-12s 直播源修正 %d 处（共 %d 组）" % (f, n, len(cfg.get("lives") or [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
