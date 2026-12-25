#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4K 站镜像优选：每个 4K 站只留实测快的域名，剔死站和拖后腿的。

依据 2026-12-25 逐个镜像实测（curl 首包 TTFB + 总耗时）：
  泡泡   pomo.mom 0.9s | pomo4k.mom 0.96s | omo1.cc 1.04s | omo3.cc 1.22s
         omo2.cc 2.49s/总 4.15s  → 剔（同样内容，慢一倍以上）
  闪电   go.sduc.store 首包 0.75s 但总耗时 12.0s、shandian.blog 503 → 剔
         sd.sduc.live 0.91s/3.87s → 只留它（这个站没有更快的了）
  蜡笔   fmcf.fun 连接失败、mmpanpan.site 503 → 剔
         tvpanpan.site 1.22s、www.tvpanpan.site 1.27s → 留
  颂歌   nxog.eu.org 0.97s、ogkk.nxog.eu.org 1.59s、430520.xyz 1.41s → 留
         nxog.fun 1.06s 但总 3.43s → 剔
  花卷   hjzhencai.top 1.12s、huanjuanwp.shop 1.50s → 都留
  荐片   zxfmj.com 0.71s → 留
  疾雷吧 xunlei8.me 1.53s（ext 是字符串，不处理）

原则：只做减法在“同一个站的镜像列表”内部，绝不删站；过滤后如果一个都不剩，
就保持原样不写 —— 宁可慢一点，也不能把站删成空的。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# 站名 -> 实测可用的镜像（按快慢排序）
PREFERRED = {
    "泡泡 | 4K": [
        "https://pomo.mom",
        "https://pomo4k.mom",
        "https://www.omo1.cc",
        "https://www.omo3.cc",
    ],
    "闪电 | 4K": [
        "http://sd.sduc.live",
    ],
    "蜡笔 | 4K": [
        "http://tvpanpan.site",
        "http://www.tvpanpan.site",
    ],
    "颂歌 | 4K": [
        "https://woog.nxog.eu.org",
        "https://ogkk.nxog.eu.org",
        "https://woog.430520.xyz",
    ],
    "花卷 | 4K": [
        "https://www.hjzhencai.top",
        "https://www.huanjuanwp.shop",
    ],
    "荐片 | 磁力": [
        "https://www.zxfmj.com",
    ],
}

FILES = ("tvbox.json", "newtv.json", "4k.json", "lite.json", "movie.json")


def norm(u):
    return str(u).rstrip("/").lower()


def tune_site(s):
    """把一个站的 ext.site 收敛到白名单；不动其余字段。"""
    name = str(s.get("name", "")).strip()
    allow = PREFERRED.get(name)
    if not allow:
        return 0
    ext = s.get("ext")
    if not isinstance(ext, dict):
        return 0
    cur = ext.get("site")
    if isinstance(cur, str):
        cur = [cur]
    if not isinstance(cur, list) or not cur:
        return 0
    allow_set = {norm(u) for u in allow}
    kept = [u for u in cur if norm(u) in allow_set]
    if not kept or len(kept) == len(cur):
        return 0
    # 按白名单的快慢顺序排，壳默认用第一个
    order = {norm(u): i for i, u in enumerate(allow)}
    kept.sort(key=lambda u: order[norm(u)])
    ext["site"] = kept
    return len(cur) - len(kept)


def main():
    total = 0
    for f in FILES:
        p = ROOT / f
        if not p.exists():
            continue
        try:
            cfg = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            print("  [skip] %s 不是合法 JSON" % f)
            continue
        n = 0
        for s in (cfg.get("sites") or []):
            n += tune_site(s)
        if n:
            p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        total += n
        print("✓ %-12s 剔除慢/死镜像 %d 个" % (f, n))
    print("合计剔除镜像域名 %d 个（站一个没删）" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
