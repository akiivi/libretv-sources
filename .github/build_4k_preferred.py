#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4K 专线（4k.json）的站序编排：老站置顶 + 清晰度优先 + 新站只往末尾补。

用户定的规矩（2026-12-25 反复强调）：
  1) 他最早用惯、最信任的那批站（玩偶哥哥、盘她/盘它三盘、夸搜/米搜夸父）
     必须留在电影线里并排最前，任何调整都只能在这个基础上做加法；
  2) 后来找的真 4K 原盘站、磁力 Remux 是补充，排老站后面；
  3) 新补的网搜站同样只能追加到最末尾，绝不插到老站前面；
  4) “更清晰的提上去”：老站之后先放真原盘/Remux，网盘分享（多为压制版）排后面。

为什么老站要单独处理：它们全是 csp_*Guard，类在全局 fan.txt 的 guard 内核里。
build_variants.py 会给 4K 分片里 pick 名单的站挂站点级 spider.jar，挂上反而
ClassNotFound、站直接废。所以这里在分片生成之后再插：去掉 jar、走全局 spider。

外部来源的取舍（2026-12-25 逐个实测，判据：能搜到片 + 内核兼容 + 域名活）：
  ✔ 饭太硬「🐌盘她┃夸父」csp_YpanSoGuard —— 内核支持，直接可用
  ✔ 快映 4K csp_PanWebShare —— suggest 接口实测返回 39 条、TTFB 0.28s
  ✘ 盘搜/易搜四盘 csp_S_zpsGuard、聚剧四盘 csp_SeedhubGuard —— 类不在我们内核，
    无 jar 时压根搜不到（不是“不能更新”），挂他人 jar 又随时失效
  ✘ 木偶 4K —— 站方主页公告“再见，我们跑路了”
  ✘ 多多 4K —— 所有接口被 JS 壳拦，验证不了能不能出片
  ✘ 八零 4K —— 域名与已有“颂歌”完全相同；满满 4K 与多多同源

主仓首位：用户要求 tvbox.json 第一屏第一个站就是玩偶哥哥（只挪位置，不删站）。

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

# 第三梯队：从主仓补的网盘搜索/磁力站（自己内核支持，零外部依赖），只追加到末尾
APPEND_LOCAL = [
    "🌈优汐┃搜搜",
    "🍄抠抠┃搜搜",
    "🧲新6V┃磁力",      # 4K Remux 种子站，主仓已在跑，电影线里补上
]

# 从公开配置里实测能搜到片、且内核兼容的网盘分享站（csp_PanWebShare 同一类）。
APPEND_PW = [
    ("快映 | 4K", ["http://38.76.197.172:12521", "http://xhban.xyz"]),
]
PW_TEMPLATE = "闪电 | 4K"   # 同内核同类的现成站，复制它的字段结构

# 老站之后的“清晰度优先”排法（2026-12-25 用户要求：更清晰的片子优先显示）。
# 依据：泡泡是 4K 原盘站、荐片/疾雷吧/新6V 是 UHD Remux 种子（单片 20G+），
# 这几个出的是真原盘；闪电/蜡笔/颂歌/花卷是网盘分享，多为压制版，排它们后面。
# 只调顺序，一个站都不删；没列进这里的站（后补的网搜站）自动排在最后。
ORDER_AFTER_LEGACY = [
    "泡泡 | 4K",
    "荐片 | 磁力",
    "疾雷吧 | 磁力",
    "🧲新6V┃磁力",
    "闪电 | 4K",
    "蜡笔 | 4K",
    "颂歌 | 4K",
    "花卷 | 4K",
]

# 从饭太硬配置里取的站（跨内核兼容的那一个），只追加到末尾
FTY_URLS = [
    "https://jijietvbox.lol/tv/fty.json",
    "https://0.wudaozhe.net/tvbox/%E9%A5%AD%E5%A4%AA%E7%A1%AC.json",
]
APPEND_FTY = ["🐌盘她┃夸父"]

MIN_4K = 12

# 主仓 tvbox.json 第一屏的第一个站（用户指定：玩偶哥哥 4K）
FIRST_SITE = "👽玩偶哥哥┃4K弹幕"

UA = "Mozilla/5.0 (compatible; tvbox-mirror/1.0)"


def hoist_first(cfg, name):
    """把指定站挪到 sites[0]；找不到返回 -1，已在首位返回 0。"""
    sites = cfg.get("sites") or []
    for i, x in enumerate(sites):
        if str(x.get("name", "")).strip() == name:
            if i == 0:
                return 0
            sites.insert(0, sites.pop(i))
            return i
    return -1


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

    if APPEND_PW:
        tpl = None
        for s0 in (cur.get("sites") or []):
            if str(s0.get("name", "")).strip() == PW_TEMPLATE:
                tpl = s0
                break
        for nm, site_list in APPEND_PW:
            if not tpl:
                print("  [warn] 4k.json 里找不到模板「%s」，跳过 %s" % (PW_TEMPLATE, nm))
                continue
            t = json.loads(json.dumps(tpl, ensure_ascii=False))
            t["name"] = nm
            t.pop("jar", None)
            ext = dict(t.get("ext") or {})
            ext["site"] = site_list
            t["ext"] = ext
            t["searchable"] = 1
            t["quickSearch"] = 1
            tail.append(t)
            tail_added.append(nm)

    used = set(added) | set(tail_added)
    rest = [s for s in (cur.get("sites") or []) if str(s.get("name", "")).strip() not in used]
    body = rest + tail
    order = {n.strip(): i for i, n in enumerate(ORDER_AFTER_LEGACY)}

    def _rank(x):
        nm = str(x.get("name", "")).strip()
        return (0, order[nm]) if nm in order else (1, 0)

    body = sorted(body, key=_rank)      # 稳定排序：没列出的保持原相对顺序，排在最后
    out = {"sites": head + body}
    for k in ("lives", "spider", "wallpaper", "flags", "logo", "notice", "parses", "rules", "doh"):
        if cur.get(k):
            out[k] = cur[k]
    if len(out["sites"]) < MIN_4K:
        print("✗ 站数不足 %d，本次不写" % MIN_4K, file=sys.stderr)
        return 0
    DST.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("✓ 4k.json：老站置顶 %s；追加补充 %s；共 %d 站"
          % ("、".join(added), "、".join(tail_added) or "-", len(out["sites"])))

    # 主仓首位：第一屏第一个站就摆玩偶哥哥（只挪位置，别的站一个不删）
    mv = hoist_first(main_cfg, FIRST_SITE)
    if mv > 0:
        SRC.write_text(json.dumps(main_cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("✓ tvbox.json 首位改为「%s」（原第 %d 位，其余站顺序不动）" % (FIRST_SITE, mv + 1))
    elif mv == 0:
        print("✓ tvbox.json 首位已经是「%s」" % FIRST_SITE)
    else:
        print("  [warn] tvbox.json 里没找到「%s」，首位不动" % FIRST_SITE)

    return 0


if __name__ == "__main__":
    sys.exit(main())
