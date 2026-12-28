#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""产物整形：让主仓回到官方 0821 的形态，同时保住 4K 分片的站点级 jar。

为什么需要这一步（2026-12-25 电视实测，用户反馈“同一份地址以前能用、后来白屏”）：
  1) 官方 0821.json 有 9 个顶层键（sites / lives / spider / parses / rules /
     flags / doh / logo / wallpaper）。我们重建时只拼了 sites/lives/spider，
     把 parses / rules / flags / doh / logo / wallpaper 全丢了。玩偶哥哥系壳
     （NewTV2 5.8.x）拿到这种残缺结构会整页白屏，而官方原版能跑。
  2) 官方 0821.json 是 0 个站点级 jar、全部走全局 fan.txt —— 泡泡/闪电/蜡笔/
     颂歌/花卷这 5 个 4K 站在官方上正是这么跑的。我们给 13 个站挂了 spider.jar，
     NEWTV2 同样会白屏；而 4k.json 是 FongMi 专用，带 jar 反而正常。
  3) fan.txt 的 md5：上游文件已更新成 9d27dfc2…，我们 fork 里那份是 f78e7f35…。
     声明必须钉住 fork 的真实值（官方 0821 声明的也正是 f78e7f35…），否则壳判
     资源异常。
  4) 搜索站数：饭太硬那份公开配置 49 站里只有 32 个参与搜索；我们原来 77 个全开，
     搜一部片被十几个源刷屏。这里把直播/听书/广播/少儿/动漫/官源 js 这类附属站
     摘出聚合搜索（站保留、点得开），影视主源一个不动。

做法：在分片都生成完之后跑，只动产物、不动上游。
  - 主仓（tvbox.json）：补齐官方顶层字段、去掉站点级 jar；
  - FongMi 分片（4k.json / lite.json / movie.json）：给 pick 里的 4K 层补回 jar；
  - 全部文件：spider 里 jar/fan.txt 的 md5 钉成 fork 的真实值；
  - 全部文件：补一条范明明 ipv4 直播源（自建 CCTV 清单之外的兜底，只加不删）；
  - newtv.json：生成主仓的完整副本（备用入口）。

守门：主仓少于 60 站、或某个文件不是合法 JSON，就跳过该文件，绝不写坏。
"""
import json
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
UPSTREAM = "https://gh-proxy.com/https://raw.githubusercontent.com/qist/tvbox/master/0821.json"
FOURK_CFG = ROOT / ".github" / "4k_sources.json"

# 官方原版有、我们必须原样带下去的顶层字段
KEEP_KEYS = ("parses", "rules", "flags", "doh", "logo", "wallpaper", "lives", "spider")

FAN_MD5 = "f78e7f35f6e342f27de9e855799248bd"   # akiivi/tvbox 里 jar/fan.txt 的真实 md5
FAN_TAIL = "jar/fan.txt"

MAIN_FILES = ("tvbox.json",)                          # NewTV2 这类壳：不吃站点级 jar
JAR_FILES = ("4k.json", "lite.json", "movie.json")    # FongMi 这类壳：4K 层要挂 jar
MIN_MAIN = 60

UA = "Mozilla/5.0 (compatible; tvbox-mirror/1.0)"

# 范明明 ipv4 直播源：社区每天自动测活、剔失效流，是国内用的人最多的一份。
# 自建 list.txt 里 48 条 CCTV 全是移动 OTT 的源（ottrrs.hl.chinamobile.com），
# 换到电信 / 联通或别的地域可能全空 —— 这条是兜底。只加不删，原有 16 条一条不动。
IPV4_LIVE = {
    "name": "范明明•ipv4",
    "type": 0,
    "url": "https://live.fanmingming.com/tv/m3u/ipv4.m3u",
    "playerType": 2,
    "epg": "http://epg.cdn.loc.cc/?ch={name}&date={date}",
    "logo": "https://live.fanmingming.com/tv/{name}.png",
}

# 非影视附属类站点：站保留、点得开、照常能看，只是不参与聚合搜索。
# 依据：饭太硬（圈内流传最广的那份配置）49 站里只有 32 个参与搜索；我们原来
# 77 个全开，搜一部片会被十几个源刷屏。这里只关“直播 / 听书 / 广播 / 少儿 /
# 动漫 / 官源 js / 教辅推送”这类附属站，影视主源一个不动。
SEARCH_OFF_WORDS = ("直播", "球迷", "听书", "评书", "相声", "广播", "少儿",
                    "急救", "推送", "AList", "预告片", "┃MV", "动漫")


def fetch(url, timeout=25, retries=3):
    last = None
    for _ in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:      # 网络抖动就退避重试
            last = e
    raise last


def load(p, default=None):
    try:
        return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
    except Exception:
        return default


def ensure_ipv4_live(cfg):
    """补一条范明明 ipv4 直播源，插在自建清单之后；已经有就不动。"""
    lives = cfg.get("lives")
    if not isinstance(lives, list) or not lives:
        return 0
    if any(str(x.get("name", "")).strip() == IPV4_LIVE["name"] for x in lives):
        return 0
    lives.insert(1, dict(IPV4_LIVE))
    return 1


def pin_fan(cfg):
    """把 spider 里 jar/fan.txt 的 md5 钉成 fork 的真实值。"""
    sp = cfg.get("spider")
    if not isinstance(sp, str) or FAN_TAIL not in sp:
        return False
    path, sep, _md5 = sp.partition(";md5;")
    new = path + sep + FAN_MD5 if sep else sp
    if new == sp:
        return False
    cfg["spider"] = new
    return True


def tune_search_scope(cfg):
    """把附属站从聚合搜索里摘出去（站本身不动，点得开）。"""
    off = []
    for s in cfg.get("sites") or []:
        name = str(s.get("name", ""))
        if not (name.strip().endswith("[js]") or any(w in name for w in SEARCH_OFF_WORDS)):
            continue
        if s.get("searchable") != 0 or s.get("quickSearch") != 0:
            s["searchable"] = 0
            s["quickSearch"] = 0
            off.append(name.strip())
    return off


def sync_multi_names():
    """多仓里的线路名带上真实站数。

    build_variants.py 生成 multi.json 时，4K 专线的站数是按“原盘 + 磁力”算的，
    不含后来才置顶插入的老站（玩偶哥哥/盘她/盘它/夸搜/米搜）和末尾追加的补充站，
    所以壳子里会显示 “4K 专线 7 站” 而实际文件是 15 站 —— 对不上就是糊弄人。
    这里在最后一步按各文件实际的 sites 长度重写名字，只改 name，不动 url。
    """
    mp = ROOT / "multi.json"
    m = load(mp)
    if not isinstance(m, dict) or not isinstance(m.get("urls"), list):
        return 0
    cnt = {}
    for f in ("tvbox.json", "4k.json", "lite.json", "movie.json"):
        c = load(ROOT / f) or {}
        cnt[f] = len(c.get("sites") or [])
    wanted = {
        "tvbox.json": "🏠 全部 %d 站（主仓）" % cnt["tvbox.json"],
        "4k.json": "🔥 4K 电影专线 %d 站（玩偶哥哥置顶 + 原盘 + Remux）" % cnt["4k.json"],
        "lite.json": "⚡ 轻量线 %d 站（4K + 快线）" % cnt["lite.json"],
        "movie.json": "🎬 电影专线 %d 站（4K + 电影采集）" % cnt["movie.json"],
    }
    n = 0
    for u in m["urls"]:
        if "备用" in str(u.get("name", "")):
            continue
        path = str(u.get("url", "")).split("?")[0]
        for f, nm in wanted.items():
            if path.endswith("/" + f) and u.get("name") != nm:
                u["name"] = nm
                n += 1
                break
    if n:
        mp.write_text(json.dumps(m, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return n


def main():
    base = None
    try:
        base = json.loads(fetch(UPSTREAM, timeout=30).decode("utf-8"))
        print("✓ 取到官方基准：顶层键 %s" % ",".join(k for k in base.keys() if k != "sites"))
    except Exception as e:
        print("  [warn] 官方基准拉取失败(%s)，本次只做去 jar 与指纹校正" % type(e).__name__)

    cfg4k = load(FOURK_CFG, {}) or {}
    j = cfg4k.get("jar") or {}
    jar_str = (j.get("url") or "") + (";md5;" + j["md5"] if j.get("md5") else "")
    pick = {str(n).strip() for n in (cfg4k.get("pick") or [])}

    for name in MAIN_FILES + JAR_FILES:
        p = ROOT / name
        cfg = load(p)
        if not isinstance(cfg, dict) or not isinstance(cfg.get("sites"), list):
            print("  [skip] %s 不是合法配置，跳过" % name)
            continue
        sites = cfg["sites"]
        if name in MAIN_FILES and len(sites) < MIN_MAIN:
            print("  [skip] %s 只有 %d 站（门槛 %d），跳过" % (name, len(sites), MIN_MAIN))
            continue

        # 1) 补齐官方顶层字段（已有的不动）
        added = []
        if base:
            for k in KEEP_KEYS:
                if not cfg.get(k) and base.get(k):
                    cfg[k] = base[k]
                    added.append(k)

        # 2) 站点级 jar：主仓去掉，FongMi 分片给 4K 层补回
        n_jar = 0
        if name in MAIN_FILES:
            for s in sites:
                if s.pop("jar", None):
                    n_jar += 1
            note = "去掉 jar %d 个" % n_jar
        else:
            for s in sites:
                if str(s.get("name", "")).strip() in pick and str(s.get("api", "")).startswith("csp_"):
                    if not s.get("jar") and jar_str:
                        s["jar"] = jar_str
                        n_jar += 1
            note = "补回 jar %d 个" % n_jar

        # 3) 钉 fan.txt 指纹
        pinned = pin_fan(cfg)

        # 4) 附属站退出聚合搜索（站不删，点得开）
        off = tune_search_scope(cfg)

        # 5) 补一条范明明 ipv4 直播源（自建 CCTV 清单之外的兜底，只加不删）
        n_live = ensure_ipv4_live(cfg)

        p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        n_search = sum(1 for x in sites if x.get("searchable") == 1)
        print("✓ %-12s 站%3d 补键[%s] %s 指纹%s 直播+%d 附属站退搜 %d 个（剩 %d 个参与搜索）"
              % (name, len(sites), ",".join(added) or "-", note,
                 "已校正" if pinned else "无需", n_live, len(off), n_search))

    # newtv.json 跟着主仓走：tvbox.json 现在就是官方形态，这份只是给
    # “地址改不了、只想换个名字”的场合留的备用，内容与主仓完全一致。
    src = load(ROOT / "tvbox.json")
    if isinstance(src, dict) and len(src.get("sites") or []) >= MIN_MAIN:
        out = dict(src)
        out["name"] = "AKIIVI-NEWTV"
        (ROOT / "newtv.json").write_text(
            json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print("✓ newtv.json 已同步为主仓完整副本（%d 站）" % len(out["sites"]))
    else:
        print("  [skip] tvbox.json 不合格，本次不更新 newtv 副本")


if __name__ == "__main__":
    sys.exit(main())
