#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自建直播清单：福建移动本地 CDN，自己存一份 txt。

为什么换（2026-12-28 电视实测定论，两轮返工）：
  第 1 版用 fanmingming 全国聚合源，281 条里 271 条要鉴权：
    188 条 channel-id/stbId、45 条 Authinfo、38 条 token。
  实测咪咕云：302 到 cache.ott.wasulive.itv.cmvideo.cn 后就是
  **403 + error code: 1034（鉴权失败）**，只能拉到 17 字节，
  播放器永远卡在“2KB/s”转圈。这类源只认运营商机顶盒，普通宽带不行。
  而且 cache.ott.* 在非移动 DNS 下会被解析到 1.1.1.1。

  第 2 版改成福建本地 CDN，但 Actions 拉 Gitee 不稳定。

  本版（第 3 版）：主源挂在 GitHub 上，Actions 必达
    AkiraNyx/cctv-iptv —— 福建移动央视直播列表，
    2026-11-20 在福建厦门移动 IPv4 上逐个过解码验过，20 路，
    含 CCTV-4K / CCTV-16 4K（实测 2160p25，15~16 Mbps），
    而且它自己每天跑 Actions 检测，死源会被换掉。
  补源用 Gitee 的《福建PLTV移动CDN版》补齐卫视与地方台（raw → API 两级回退）。

  两路都基于福建移动本地 CDN（*.hvs.fj.chinamobile.com），免机顶盒鉴权。

每天：
  1. 拉央视主源 + 福建全套；
  2. CCTV 组里 4K 台置顶，其余按台号；卫视/精品保持原名；
  3. 一个 CCTV 都拿不到就不写（保留仓库里上一份，不拿半成品覆盖）；
  4. 顺手把配置里指错的直播源改成自己的 live.txt。
"""
import base64
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "live.txt"

# 主源：福建移动央视（GitHub，每日自检，含真 4K）
AK_M3U = "https://raw.githubusercontent.com/AkiraNyx/cctv-iptv/main/cctv.m3u"
# 补源：福建 PLTV 移动 CDN 版（Gitee，含卫视与地方台）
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
    try:
        rows = parse_m3u(fetch(AK_M3U))
        print("  福建移动央视主源 → %d 条" % len(rows))
        return rows
    except Exception as e:
        print("  [warn] 央视主源拉不到（%s）" % type(e).__name__)
        return []


def get_fj():
    try:
        rows = parse_csv(fetch(FJ_RAW, FJ_HEAD))
        if len(rows) >= 80:
            print("  福建全套（raw）→ %d 条" % len(rows))
            return rows
        print("  [warn] raw 只拿到 %d 条" % len(rows))
    except Exception as e:
        print("  [warn] raw 失败（%s），转 API" % type(e).__name__)
    try:
        j = json.loads(fetch(FJ_API, FJ_HEAD))
        rows = parse_csv(base64.b64decode(j["content"]).decode("utf-8", "ignore"))
        print("  福建全套（api）→ %d 条" % len(rows))
        return rows
    except Exception as e:
        print("  [warn] API 也失败（%s）" % type(e).__name__)
        return []


def group_of(name):
    if re.match(r'CCTV', name, re.I):
        return "CCTV"
    if "卫视" in name:
        return "卫视"
    return "精品"


def is4k(name, url):
    return bool(re.search(r'4K|2160', name, re.I))


def ch_no(name):
    m = re.match(r'CCTV[\s\-_]?(\d+)', name, re.I)
    return int(m.group(1)) if m else 500


def build_txt():
    rows = get_ak() + get_fj()
    seen, uniq = set(), []
    for nm, u in rows:
        if (nm, u) in seen:
            continue
        seen.add((nm, u))
        uniq.append((nm, u))

    cctv = [r for r in uniq if group_of(r[0]) == "CCTV"]
    if len(cctv) < 8:
        print("✗ 央视只拿到 %d 条，不写，保留仓库里上一份" % len(cctv))
        return 0

    order = {"CCTV": 0, "卫视": 1, "精品": 2}

    def sort_key(r):
        nm = r[0]
        # CCTV 组：4K 台置顶，其余按台号
        return (order[group_of(nm)],
                0 if is4k(nm, r[1]) else 1,
                ch_no(nm),
                nm)

    # 卫视/精品不参与 4K 置顶（保持原顺序）
    def sort_key2(r):
        g = group_of(r[0])
        if g == "CCTV":
            return (0, 0 if is4k(r[0], r[1]) else 1, ch_no(r[0]), r[0])
        return (order[g], 0, 0, r[0])

    uniq.sort(key=sort_key2)
    lines, last = [], None
    for nm, u in uniq:
        g = group_of(nm)
        if g != last:
            lines.append(g + ",#genre#")
            last = g
        lines.append(nm + "," + u)
    txt = "\n".join(lines) + "\n"
    OUT.write_text(txt, encoding="utf-8")
    print("✓ live.txt：%d 条（央视 %d，4K %d）%d 字节"
          % (len(uniq), len(cctv), sum(1 for r in uniq if is4k(r[0], r[1])), len(txt)))
    return len(uniq)


def entry(name, url):
    return {"name": name, "type": 0, "url": url, "playerType": 2, "epg": EPG, "logo": LOGO}


def fix_lives(cfg):
    lives = cfg.get("lives")
    if not isinstance(lives, list) or not lives:
        return 0
    n, main_idx = 0, None
    for i, x in enumerate(lives):
        if str(x.get("name", "")) in ("范明明•ipv4", LIVE_NAME, "奶牛直播•每日体检"):
            x.update({"type": 0, "url": LIVE_URL, "playerType": 2, "epg": EPG, "logo": LOGO})
            x["name"] = LIVE_NAME
            main_idx, n = i, n + 1
            break
    if main_idx is None:
        lives.insert(1, entry(LIVE_NAME, LIVE_URL))
        main_idx, n = 1, n + 1
    if not any(str(x.get("name", "")) == BACKUP_NAME for x in lives):
        lives.insert(main_idx + 1, entry(BACKUP_NAME, BACKUP_URL))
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
            print("✓ %-12s 直播源修正 %d 处" % (f, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
