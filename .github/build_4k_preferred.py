# -*- coding: utf-8 -*-
"""把「老主力站」置顶到 4K 线最前，后面才是新筛的 4K 补充站。

用户的要求：他最早用惯、最信任的那批站（玩偶哥哥、盘她/盘它三盘、夸搜/米搜夸父）
必须留在电影线里并排最前；后来新找的真 4K 原盘站（泡泡/闪电/蜡笔/颂歌/花卷）
和磁力 Remux 只作为补充排在后面，不能把老站挤掉。

为什么单独一步：这些站全是 csp_*Guard，类在全局 fan.txt 的 guard 内核里。
build_variants.py 会给 4K 分片的站挂站点级 spider.jar，挂上反而 ClassNotFound，
站直接废。所以这里在分片生成之后再插：去掉 jar、走全局 spider、强制开搜索。

每天运行；tvbox.json 里找不到某站时只跳过该站，一个都找不到就不动 4k.json。
"""
import json
import pathlib
import sys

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

MIN_4K = 6


def main():
    if not (SRC.exists() and DST.exists()):
        print("✗ 缺 tvbox.json 或 4k.json，跳过")
        return 0
    main_cfg = json.loads(SRC.read_text(encoding="utf-8"))
    cur = json.loads(DST.read_text(encoding="utf-8"))
    by_name = {}
    for s in (main_cfg.get("sites") or []):
        by_name.setdefault(str(s.get("name", "")).strip(), s)

    head, added = [], []
    for n in LEGACY:
        s = by_name.get(n.strip())
        if not s:
            print("  [warn] tvbox.json 里没有「%s」，跳过" % n)
            continue
        t = dict(s)
        t.pop("jar", None)          # 关键：走全局 fan.txt，不挂 4K 专用 jar
        t["searchable"] = 1
        t["quickSearch"] = 1
        head.append(t)
        added.append(n)
    if not added:
        print("✗ 老站一个都没找到，4k.json 保持原样")
        return 0

    rest = [s for s in (cur.get("sites") or [])
            if str(s.get("name", "")).strip() not in added]
    out = {"sites": head + rest}
    for k in ("lives", "spider", "wallpaper", "flags", "logo", "notice"):
        if cur.get(k):
            out[k] = cur[k]
    if len(out["sites"]) < MIN_4K:
        print("✗ 站数不足 %d，本次不写" % MIN_4K, file=sys.stderr)
        return 0
    DST.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("✓ 4k.json 老站置顶：%s（共 %d 站）" % ("、".join(added), len(out["sites"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
