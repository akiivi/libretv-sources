#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4K 专线（4k.json）的站序编排：老站置顶 + 新站只往末尾补。

用户定的规矩（2026-12-25 两次强调）：
  1) 他最早用惯、最信任的那批站（玩偶哥哥、盘她/盘它三盘、夸搜/米搜夸父）
     必须留在电影线里并排最前，任何调整都只能在这个基础上做加法；
  2) 后来找的真 4K 原盘站（泡泡/闪电/蜡笔/颂歌/花卷）、磁力 Remux
     （荐片/疾雷吧）是补充，只能排在后面；
  3) 新补的网盘搜索站同样只能追加到最末尾，绝不插到老站前面。

为什么老站要单独处理：它们全是 csp_*Guard，类在全局 fan.txt 的 guard 内核里。
build_variants.py 会给 4K 分片的站挂站点级 spider.jar，挂上反而 ClassNotFound、
站直接废。所以这里在分片生成之后再插：去掉 jar、走全局 spider、强制开搜索。

饭太硬那份公开配置里，能跨内核直接用的只有「🐌盘她┃夸父」（csp_YpanSoGuard）。
他家的「🎈盘搜┃四盘 / 🦋易搜┃四盘」用 csp_S_zpsGuard、「💡聚剧┃四盘」用
csp_SeedhubGuard，我们的 fan.txt 里没有这些类，硬加就是 ClassNotFound 的死站
（这条按用户“不要假的能连通”的底线处理：不加）。另外 🎈盘搜 的域名
107.173.211.148 实测 503，也已失效。

守门：老站一个都找不到、或站数少于 MIN_4K，就不写，线上保持上一版。
"""
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tvbox.json"
DST = ROOT / "4k.json"

# 第一梯队：老主力站（用户指定必须保留、且排最前）
LEGACY = [
    "👽玩偶哥哥┃4K弹幕",
    "🐟盘她┃三盘",
    "👻盘它┃三盘",
    "😻夸搜┃夸父",
    "🦋米搜┃夸父",
]

# 第三梯队：从主仓补的四网盘搜索站（自己内核支持，零外部依赖），只追加到末尾
APPEND_LOCAL = [
    "🌈优汐┃搜搜",
    "🍄抠抠┃搜搜",
]

# 从饭太硬配置里取的站（跨内核兼容的那一个），只追加到末尾
FTY_URLS = [
    "https://jijietvbox.lol/tv/fty.json",
    "https://0.wudaozhe.net/tvbox/%E9%A5%AD%E5%A4%AA%E7%A1%AC.json",
]
APPEND_FTY = ["🐌盘她┃夸父"]

MIN_4K = 12
UA = "Mozilla/5.0 (compatible; tvbox-mirror/1.0)"


def fetch_json(urls, timeout=25):
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception:
            continue
    return None


def main():
    if not (SRC.exists() and DST.exists()):
        print("✗ 缺 tvbox.json 或 4k.json，跳过")
        return 0
    main_cfg = json.loads(SRC.read_text(encoding="utf-8"))
    cur = json.loads(DST.read_text(encoding="utf-8"))
    by_name = {}
    for s in (main_cfg.get("sites") or []):
        by_name.setdefault(str(s.get("name", "")).strip(), s)

    def clean(s, name):
        t = dict(s)
        t.pop("jar", None)          # 关键：走全局 fan.txt，不挂站点级 jar
        t["name"] = name
        t["searchable"] = 1
        t["quickSearch"] = 1
        return t

    head, added = [], []
    for n in LEGACY:
        s = by_name.get(n.strip())
        if not s:
            print("  [warn] tvbox.json 里没有「%s」，跳过" % n)
            continue
        head.append(clean(s, n))
        added.append(n)
    if not added:
        print("✗ 老站一个都没找到，4k.json 保持原样")
        return 0

    tail, tail_added = [], []
    for n in APPEND_LOCAL:
        s = by_name.get(n.strip())
        if not s:
            print("  [warn] 主仓里没有「%s」，跳过" % n)
            continue
        tail.append(clean(s, n))
        tail_added.append(n)

    if APPEND_FTY:
        fty = fetch_json(FTY_URLS)
        if fty:
            fty_map = {str(x.get("name", "")).strip(): x for x in (fty.get("sites") or [])}
            for n in APPEND_FTY:
                s = fty_map.get(n)
                if not s:
                    print("  [warn] 饭太硬配置里没有「%s」，跳过" % n)
                    continue
                tail.append(clean(s, n))
                tail_added.append(n)
        else:
            print("  [warn] 饭太硬配置拉不到，本次只补主仓那几个站")

    used = set(added) | set(tail_added)
    rest = [s for s in (cur.get("sites") or []) if str(s.get("name", "")).strip() not in used]
    out = {"sites": head + rest + tail}
    for k in ("lives", "spider", "wallpaper", "flags", "logo", "notice", "parses", "rules", "doh"):
        if cur.get(k):
            out[k] = cur[k]
    if len(out["sites"]) < MIN_4K:
        print("✗ 站数不足 %d，本次不写" % MIN_4K, file=sys.stderr)
        return 0
    DST.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("✓ 4k.json：老站置顶 %s；追加补充 %s；共 %d 站"
          % ("、".join(added), "、".join(tail_added) or "-", len(out["sites"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
