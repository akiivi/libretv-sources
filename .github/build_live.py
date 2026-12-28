#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自建直播清单：福建移动本地 CDN，自己存一份 txt。

关键结论（2026-12-28 实测定论）：
  1. 全国聚合源（fanmingming）281 条里 271 条要机顶盒鉴权：
     咪咕云 302 到 cache.ott.wasulive.itv.cmvideo.cn 后就是 403 +
     error code: 1034，只回 17 字节，播放器永远卡 2KB/s。
  2. 福建本地 CDN 有两条路，必须把「实测通过」那条排第一：
       zterr.hvs.fj.chinamobile.com:6060  ← AkiraNyx 2026-11-20 在厦门移动
                                            IPv4 上逐台解码验过，可信度最高
       cmhiott.hvs.fj.chinamobile.com     ← Gitee 那份，未在中国家宽实测
  3. 所以本脚本把 AkiraNyx 的 20 路（含 CCTV-4K / CCTV-16 4K 实测 2160p25
     15~16Mbps）放在每个台的最前面，Gitee 那 250 条作为多码率备线排在后面。

2026-12-28 晚 用户要求：壳里直播源太多太乱，精简。
  另外加一条公网测试源（hacks.tools 央视分类，海外实测每条 200 可拉），
  用来区分「福建移动 CDN 限制」还是「壳/网络问题」。

每天：
  1. 拉 AkiraNyx/cctv-iptv 的 cctv.m3u（GitHub，Actions 必达，每日自检）；
  2. 拉 Gitee 《福建PLTV移动CDN版》补卫视与地方台（raw → API 两级回退）；
  3. CCTV 组：4K 台置顶，其次实测通过的，再按台号与码率；
  4. 一个 CCTV 都拿不到就不写（保留仓库上一份，不拿半成品覆盖）。
"""
import base64
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "live.txt"

AK_M3U = "https://raw.githubusercontent.com/AkiraNyx/cctv-iptv/main/cctv.m3u"
FJ_NAME = "%E7%A6%8F%E5%BB%BAPLTV%E7%A7%BB%E5%8A%A8CDN%E7%89%88.txt"
FJ_RAW = "https://gitee.com/longzai2651/china-mobile-my-iptv/raw/master/" + FJ_NAME
FJ_API = "https://gitee.com/api/v5/repos/longzai2651/china-mobile-my-iptv/contents/" + FJ_NAME
FJ_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
           "Referer": "https://gitee.com/"}

CDN = "https://cdn.jsdelivr.net/gh/akiivi/libretv-sources@main/live.txt"
LIVE_NAME = "奶牛直播•福建移动"
LIVE_URL = CDN
BACKUP_NAME = "奶牛直播•备用入口"
BACKUP_URL = "https://gh-proxy.org/https://raw.githubusercontent.com/akiivi/libretv-sources/main/live.txt"
TEST_NAME = "奶牛直播•通用测试源"
TEST_URL = ("https://live.hacks.tools/tv/ipv4/categories/"
            "%E5%A4%AE%E8%A7%86%E9%A2%91%E9%81%93.txt")   # 央视分类：CCTV5/8/12/13/16 + CGTN
RADIO_NAME = "初秋语•电台"

LOGO = "https://gh-proxy.com/https://raw.githubusercontent.com/fanmingming/live/main/tv/{name}.png"
EPG = "http://epg.cdn.loc.cc/?ch={name}&date={date}"

FILES = ("tvbox.json", "newtv.json", "4k.json", "lite.json", "movie.json")
UA = {"User-Agent": "okhttp/3.15"}


def fetch(url, head=None, timeout=45):
    req = urllib.request.Request(url, headers=head or UA)
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")


def parse_m3u(text):
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    out, i = [], 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF"):
            url = lines[i + 1] if i + 1 < len(lines) and not lines[i + 1].startswith("#") else ""
            if url.startswith("http"):
                out.append((lines[i].rsplit(",", 1)[-1].strip(), url))
            i += 2
        else:
            i += 1
    return out


def parse_csv(text):
    out = []
    for l in text.splitlines():
        l = l.strip()
        if not l or l.endswith("#genre#") or l.startswith("#"):
            continue
        if "," not in l:
            continue
        nm, u = l.split(",", 1)
        nm, u = nm.strip(), u.strip()
        if u.startswith("http") and nm:
            out.append((nm, u))
    return out


def get_ak():
    """实测过的 20 路，优先级 0。"""
    try:
        rows = [(nm, u, 0) for nm, u in parse_m3u(fetch(AK_M3U))]
        print("  福建央视实测主源（zterr:6060）→ %d 条" % len(rows))
        return rows
    except Exception as e:
        print("  [warn] 主源拉不到（%s）" % type(e).__name__)
        return []


def get_fj():
    """Gitee 全量，优先级 1。"""
    for tag, fn in (("raw", lambda: parse_csv(fetch(FJ_RAW, FJ_HEAD))),
                    ("api", lambda: parse_csv(base64.b64decode(
                        json.loads(fetch(FJ_API, FJ_HEAD))["content"]).decode("utf-8", "ignore")))):
        try:
            rows = fn()
            if len(rows) >= 50:
                print("  福建全套（%s）→ %d 条" % (tag, len(rows)))
                return [(nm, u, 1) for nm, u in rows]
            print("  [warn] %s 只给 %d 条" % (tag, len(rows)))
        except Exception as e:
            print("  [warn] %s 失败（%s）" % (tag, type(e).__name__))
    return []


def group_of(name):
    if re.match(r'CCTV', name, re.I):
        return "CCTV"
    if "卫视" in name:
        return "卫视"
    return "精品"


def is4k(name):
    return bool(re.search(r'4K|2160', name, re.I))


def ch_no(name):
    m = re.match(r'CCTV[\s\-_]?(\d+)', name, re.I)
    return int(m.group(1)) if m else 500


def mbps(name):
    m = re.search(r'(\d+)M(\d+)', name)
    return int(m.group(1)) if m else 0


def build_txt():
    rows = get_ak() + get_fj()
    seen, uniq = set(), []
    for nm, u, src in rows:
        if u in seen:
            continue
        seen.add(u)
        uniq.append((nm, u, src))

    cctv = [r for r in uniq if group_of(r[0]) == "CCTV"]
    if len(cctv) < 8:
        print("✗ 央视只拿到 %d 条，不写，保留上一份" % len(cctv))
        return 0

    order = {"CCTV": 0, "卫视": 1, "精品": 2}

    def sort_key(r):
        nm, u, src = r
        g = group_of(nm)
        if g == "CCTV":
            # 4K 置顶 → 实测通过的优先 → 台号 → 码率降序
            return (0, 0 if is4k(nm) else 1, src, ch_no(nm), -mbps(nm), nm)
        return (order[g], 0, src, 0, 0, nm)

    uniq.sort(key=sort_key)
    lines, last = [], None
    for nm, u, src in uniq:
        g = group_of(nm)
        if g != last:
            lines.append(g + ",#genre#")
            last = g
        lines.append(nm + "," + u)
    txt = "\n".join(lines) + "\n"
    OUT.write_text(txt, encoding="utf-8")
    print("✓ live.txt：%d 条（央视 %d，实测过的 %d，4K %d）%d 字节"
          % (len(uniq), len(cctv), sum(1 for r in uniq if r[2] == 0),
             sum(1 for r in uniq if is4k(r[0])), len(txt)))
    return len(uniq)


def entry(name, url):
    return {"name": name, "type": 0, "url": url, "playerType": 2, "epg": EPG, "logo": LOGO}


def prune_lives(cfg):
    """按用户要求精简：直播源只留 4 条，其余（已死的 tv.iill.top / 范明明 ipv6 /
    YueChan 组播 / 404 的 MemoryC、肥猫、Ray、俊于 / 无用的油管等）全部删掉。"""
    lives = cfg.get("lives")
    if not isinstance(lives, list):
        return 0
    before = len(lives)
    keep_radio = None
    for x in lives:
        if isinstance(x, dict) and str(x.get("name", "")) == RADIO_NAME:
            keep_radio = x
            break
    out = [entry(LIVE_NAME, LIVE_URL), entry(BACKUP_NAME, BACKUP_URL), entry(TEST_NAME, TEST_URL)]
    if keep_radio is not None:
        out.append(keep_radio)
    cfg["lives"] = out
    return before - len(out)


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
        n = prune_lives(cfg)
        p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("✓ %-12s 直播源精简：%d 条 → %d 条" % (f, n + len(cfg.get("lives") or []), len(cfg.get("lives") or [])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
