#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把构建好的 tvbox.json 拆成「多仓入口 + 分片单仓」。

只读 tvbox.json，不改它；产物全是新增文件，任何一步失败都不影响主订阅：

  multi.json   多仓（{"urls":[{name,url}]}），影视仓 / FongMi 里可切线路
  4k.json      原盘/网盘分享 + 磁力 Remux（顺序 = pick；剔除网盘直连与配置中心）
  movie.json   4K 层 + 电影向采集站（动漫/少儿/听书/广播/直播/教学等不进）
  lite.json    轻量线：4K 原盘分享站 + 快手线采集站，专治 80 站全局搜索要等太久

设计约束：
  1. 站点定义整块复制，不做任何改写 —— ext/api/jar 原样保留，保证与主仓同源同版。
  2. 单仓必须带 spider 与 lives，否则 csp_* 类站点会 ClassNotFound、直播也没了。
  3. 数量守门：4K 专线少于 MIN_4K_SHARD、或电影站少于 30，本次不写文件，
     线上保持上一版（不删、不清零），日志里说明原因。
"""

import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tvbox.json"
FOURK_CFG = ROOT / ".github" / "4k_sources.json"
PUB_CFG = ROOT / ".github" / "publish.json"

REPO = os.environ.get("GITHUB_REPOSITORY") or "akiivi/libretv-sources"
BRANCH = os.environ.get("GITHUB_REF_NAME") or "main"

# 线路前缀：主用 ghproxy.net（实测提交后立刻拿新版），备用 gh-proxy.com（最快但会压旧版）
LINE = [
    ("ghproxy.net", "https://ghproxy.net/https://raw.githubusercontent.com/{repo}/{branch}/{path}"),
    ("gh-proxy.com", "https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/{branch}/{path}"),
]

# 不进「电影专线」的类别（按站名关键词判，一条都不删，只是不放进这个分片）
NOT_MOVIE = [
    "配置中心", "神秘的哥哥们",            # 纯入口站，本身没片子
    "动漫", "少儿", "哔哩",                # 动画 / 番剧
    "听书", "评书", "相声", "广播", "音频", "音乐", "MV",  # 音频类
    "直播", "球迷", "看球", "斗鱼", "虎牙", "电视",        # 直播类
    "教学", "急救", "预告", "推送",          # 工具 / 非影视
]

MIN_MOVIE = 30

# 4K 专线里绝对不要的：配置中心是设置面板，壳子会把它当首页/接口接管掉，
# 首页会变成“配置中心”页面、4K 内容反而被挤到后面。
PURE_4K_DROP = ["配置中心"]

# 网盘「直连」类：播的是用户自己网盘里的文件，公共搜索搜不到别人分享的片子。
# 用户网盘里没存货，所以这类不进 4K 专线（主仓里照旧保留）。
PAN_DIRECT = {"csp_PanAli", "csp_PanQuark", "csp_PanUC", "csp_PanBaidu", "csp_PanXunlei"}

# 磁力检索类：真 4K Remux（单片 20G+ 原盘）最主要的来源，进 4K 专线，
# 并强制打开搜索（主仓里它们仍按 publish.json 的 search_exclude 不参与聚合搜索）。
MAGNET = {"csp_JianPian", "csp_Xunlei8"}

# 轻量线只认「快手线」（.github/fast_sources.json 里那几个实测 <2s 的采集站，站名前缀是闪电）
FAST_PREFIX = "⚡"
MIN_LITE = 10

# 4k.json 的下限：原盘分享 5 站 + 磁力 2 站，少于 6 站就判定构建异常，不覆盖线上
MIN_4K_SHARD = 6


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(obj.get("sites", []))


def shard(main, sites):
    """按主仓的结构拼一个单仓：站点 + 直播 + spider 三件套原样带走。"""
    out = {"sites": sites}
    if main.get("lives"):
        out["lives"] = main["lives"]
    if main.get("spider"):
        out["spider"] = main["spider"]
    for k in ("wallpaper", "flags", "logo", "notice"):
        if main.get(k):
            out[k] = main[k]
    return out


def main():
    if not SRC.exists():
        print("✗ 找不到 tvbox.json，跳过", file=sys.stderr)
        return 0
    data = load(SRC)
    sites = data.get("sites") or []
    if not sites:
        print("✗ tvbox.json 里没有 sites，跳过", file=sys.stderr)
        return 0

    pub = load(PUB_CFG) if PUB_CFG.exists() else {}
    min_4k = int(pub.get("min_4k", 11))

    # ---- 4K 分片：按 pick 顺序取，取不到的跳过 ----
    pick = []
    if FOURK_CFG.exists():
        pick = load(FOURK_CFG).get("pick") or []
    by_name = {}
    for s in sites:
        by_name.setdefault(str(s.get("name", "")).strip(), s)
    fourk = [by_name[n.strip()] for n in pick if n.strip() in by_name]

    # 4K 专线 = 原盘/网盘分享（真 20G+ 原盘）+ 磁力检索（4K Remux 主力来源）。
    # 不要网盘「直连」（播的是用户自己网盘，公共搜索没内容），不要配置中心（设置面板会接管首页）。
    # 电影专线仍用完整 fourk（含直连），两边互不影响。
    fourk_share = [s for s in fourk
                   if not any(k in str(s.get("name", "")) for k in PURE_4K_DROP)
                   and str(s.get("api", "")) not in PAN_DIRECT
                   and str(s.get("api", "")) not in MAGNET]
    magnets = []
    for s in fourk:
        if str(s.get("api", "")) in MAGNET:
            forced = dict(s)
            forced["searchable"] = 1
            forced["quickSearch"] = 1
            magnets.append(forced)
    fourk_pure = fourk_share + magnets

    if len(fourk) < min_4k:
        print(f"✗ 4K 只凑到 {len(fourk)} 站（门槛 {min_4k}），本次不写任何分片，线上保持上一版",
              file=sys.stderr)
        return 0

    # ---- 电影分片：4K 层全要，其余按关键词剔除非电影类 ----
    fourk_names = {str(s.get("name", "")).strip() for s in fourk}
    movie = list(fourk)
    for s in sites:
        name = str(s.get("name", "")).strip()
        if name in fourk_names:
            continue
        if any(k in name for k in NOT_MOVIE):
            continue
        movie.append(s)

    if len(fourk_pure) < MIN_4K_SHARD:
        print(f"✗ 4K 专线只凑到 {len(fourk_pure)} 站（门槛 {MIN_4K_SHARD}），本次不写 4k.json，"
              "线上保持上一版", file=sys.stderr)
        fourk_pure = None

    if len(movie) < MIN_MOVIE:
        print(f"✗ 电影分片只有 {len(movie)} 站（门槛 {MIN_MOVIE}），本次不写，线上保持上一版",
              file=sys.stderr)
        return 0

    # ---- 轻量分片：4K 原盘分享站 + 快手线采集站，全局搜索不必等 80 个站 ----
    lite = None
    if fourk_pure is not None:
        fast = [s for s in sites if str(s.get("name", "")).strip().startswith(FAST_PREFIX)
                and not any(k in str(s.get("name", "")) for k in PURE_4K_DROP)]
        cand = list(fourk_share) + fast
        if len(cand) >= MIN_LITE:
            lite = cand
        else:
            print(f"✗ 轻量线只有 {len(cand)} 站（门槛 {MIN_LITE}），本次不写 lite.json" , file=sys.stderr)

    if fourk_pure is None:
        n_all = len(load(ROOT / "4k.json").get("sites", [])) if (ROOT / "4k.json").exists() else 0
    else:
        n_all = dump(ROOT / "4k.json", shard(data, fourk_pure))
    n_movie = dump(ROOT / "movie.json", shard(data, movie))
    if lite is None:
        n_lite = len(load(ROOT / "lite.json").get("sites", [])) if (ROOT / "lite.json").exists() else 0
    else:
        n_lite = dump(ROOT / "lite.json", shard(data, lite))

    # ---- 多仓：每条 = 一个分片 × 一条线路 ----
    def url(line_idx, path):
        return LINE[line_idx][1].format(repo=REPO, branch=BRANCH, path=path)

    urls = [
        {"name": f"🏠 全部 {len(sites)} 站（主仓）", "url": url(0, "tvbox.json")},
        {"name": f"🔥 4K 专线 {n_all} 站（原盘 + Remux）", "url": url(0, "4k.json")},
        {"name": f"⚡ 轻量线 {n_lite} 站（4K + 快线）", "url": url(0, "lite.json")},
        {"name": f"🎬 电影专线 {n_movie} 站（4K + 电影采集）", "url": url(0, "movie.json")},
        {"name": f"🔁 全部站（备用线 {LINE[1][0]}）", "url": url(1, "tvbox.json")},
        {"name": "🔥 4K 专线（备用线）", "url": url(1, "4k.json")},
    ]
    multi = {"urls": urls}
    dump(ROOT / "multi.json", multi)

    print(f"✓ multi.json：{len(urls)} 条线路")
    print(f"✓ 4k.json：{n_all} 站")
    print(f"✓ lite.json：{n_lite} 站")
    print(f"✓ movie.json：{n_movie} 站")

    # ---- 自检：单仓必须带 spider，否则 csp_* 站全废 ----
    for f in ("4k.json", "lite.json", "movie.json"):
        d = load(ROOT / f)
        assert d.get("spider"), f"{f} 缺 spider"
        assert d.get("sites"), f"{f} 缺 sites"
        need_jar = [s["name"] for s in d["sites"] if str(s.get("api", "")).startswith("csp_")]
        print(f"  {f}: {len(d['sites'])} 站 / spider ok / 依赖 jar 的 csp_* 站 {len(need_jar)} 个")
    return 0


if __name__ == "__main__":
    sys.exit(main())
