#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""自建直播清单：福建移动本地 CDN 版 PLTV，自己存一份 txt。

为什么推翻重做（2026-12-28 电视实测定论）：
  上一版用的是 fanmingming 的全国聚合源，281 条里 271 条是要鉴权的：
    188 条 channel-id/stbId、45 条 Authinfo、38 条 token。
  实测咪咕云那条：302 跳到 cache.ott.wasulive.itv.cmvideo.cn，再到第二跳就是
  **403 + error code: 1034（鉴权失败）**，只能拉到 17 字节 —— 播放器就永远卡在
  “2KB/s”转圈。原因是这类源只认证运营商机顶盒（MAC/STBID 绑定），普通宽带不行。

  而福建移动自己的本地 CDN 域名 cmhiott.hvs.fj.chinamobile.com（解析到
  39.135.225.34，福建移动节点）是免鉴权的，且频道名自带码率：
    CCTV1 8M1080 / CCTV1 4M1080 / CCTV16 25M2160 / CCTV4K 16M2160
  —— 名字里带码率和分辨率，排序时直接按码率降序，最清晰的排最前，
  正好对上用户“我要知道哪个更清晰、把清晰的提上去”的要求。

每天：
  1. 拉 Gitee 上维护的《福建PLTV移动CDN版》（约 250 条）；
  2. 拉不到就保留仓库里上一份 live.txt 不动（不拿半成品覆盖）；
  3. 分 CCTV / 卫视 / 精品 三组，组内按频道号 + 码率降序（25M > 16M > 8M > 4M）；
  4. 顺手把配置里指错的直播源改成自己的 live.txt。
"""
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "live.txt"

# 福建移动本地 CDN 源（Gitee 维护）。URL 里的中文要编码。
FJ_URL = ("https://gitee.com/longzai2651/china-mobile-my-iptv/raw/master/"
          "%E7%A6%8F%E5%BB%BAPLTV%E7%A7%BB%E5%8A%A8CDN%E7%89%88.txt")
FJ_HEAD = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
           "Referer": "https://gitee.com/"}

# 兑底：全国聚合源（大部分要鉴权，只在前者完全拉不到时补点基础频道）
PROXY = "https://gh-proxy.com/"
RAW_FMM = "https://raw.githubusercontent.com/fanmingming/live/main/tv/m3u/"
FMM = [PROXY + RAW_FMM + "index.m3u", PROXY + RAW_FMM + "itv.m3u"]

CDN = "https://cdn.jsdelivr.net/gh/akiivi/libretv-sources@main/live.txt"
LIVE_NAME = "奶牛直播•每日体检"
LIVE_URL = CDN
BACKUP_NAME = "奶牛直播•备用入口"
BACKUP_URL = "https://gh-proxy.org/https://raw.githubusercontent.com/akiivi/libretv-sources/main/live.txt"
IPV6_URL = PROXY + RAW_FMM + "ipv6.m3u"
LOGO = PROXY + "https://raw.githubusercontent.com/fanmingming/live/main/tv/{name}.png"
EPG = "http://epg.cdn.loc.cc/?ch={name}&date={date}"

FILES = ("tvbox.json", "newtv.json", "4k.json", "lite.json", "movie.json")
MIN_ROWS = 80          # 少于这个数就当作没拉到，不写
UA = {"User-Agent": "okhttp/3.15"}


def fetch(url, head=None, timeout=40):
    req = urllib.request.Request(url, headers=head or UA)
    return urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "ignore")


def parse_csv(text):
    """Gitee 那份是 名字,url 的纯 txt（没有 #genre# 行）。"""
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


def brk(name):
    """从 “CCTV1 8M1080” 里抽出 (8, 1080)，没有就 (0,0)。"""
    m = re.search(r'(\d+)M(\d+)', name)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def group_of(name):
    if re.match(r'CCTV', name, re.I):
        return "CCTV"
    if "卫视" in name:
        return "卫视"
    return "精品"


def ch_no(name):
    if re.match(r'CCTV\s*4K', name, re.I):
        return 999
    m = re.match(r'CCTV[\s\-_]?(\d+)', name, re.I)
    return int(m.group(1)) if m else 500


def build_txt():
    rows = []
    try:
        txt = fetch(FJ_URL, FJ_HEAD)
        got = parse_csv(txt)
        print("  福建移动 CDN 版 → %d 条" % len(got))
        rows += got
    except Exception as e:
        print("  [warn] 福建源拉不到（%s: %s）" % (type(e).__name__, e))

    if len(rows) < MIN_ROWS:
        print("  福建源不够，用全国聚合源兑底")
        for u in FMM:
            try:
                rows += parse_m3u(fetch(u))
                print("  %s → +%d 条" % (u.rsplit("/", 1)[-1], len(rows)))
            except Exception as e:
                print("  [warn] %s 拉不到" % u.rsplit("/", 1)[-1])

    # 去重（同名同址）
    seen, uniq = set(), []
    for nm, u in rows:
        if (nm, u) in seen:
            continue
        seen.add((nm, u))
        uniq.append((nm, u))

    if len(uniq) < MIN_ROWS:
        print("✗ 只有 %d 条（< %d），保留仓库里上一份 live.txt 不动" % (len(uniq), MIN_ROWS))
        return 0

    order = {"CCTV": 0, "卫视": 1, "精品": 2}

    def sort_key(r):
        nm, u = r
        m, h = brk(nm)
        return (order[group_of(nm)], ch_no(nm), -m, -h, nm)

    uniq.sort(key=sort_key)
    lines, last = [], None
    for nm, u in uniq:
        g = group_of(nm)
        if g != last:
            lines.append(g + ",#genre#")
            last = g
        lines.append(nm + "," + u)
    txt = "\n".join(lines) + "\n"
    OUT.write_text(txt, encoding="utf-8")
    cctv = sum(1 for r in uniq if group_of(r[0]) == "CCTV")
    uhd = sum(1 for r in uniq if brk(r[0])[1] >= 2160)
    print("✓ live.txt：%d 条（央视 %d，2160p %d）%d 字节" % (len(uniq), cctv, uhd, len(txt)))
    return len(uniq)


def entry(name, url):
    return {"name": name, "type": 0, "url": url, "playerType": 2, "epg": EPG, "logo": LOGO}


def fix_lives(cfg):
    lives = cfg.get("lives")
    if not isinstance(lives, list) or not lives:
        return 0
    n, main_idx = 0, None
    for i, x in enumerate(lives):
        if str(x.get("name", "")) in ("范明明•ipv4", LIVE_NAME):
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
    for x in lives:
        if str(x.get("name", "")) == "范明明•ipv6":
            if "live.fanmingming" in str(x.get("url", "")):
                x["url"] = IPV6_URL
                n += 1
            if "live.fanmingming" in str(x.get("logo", "")):
                x["logo"] = LOGO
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
