#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把「用户首选站」插到 4K 线最前。

为什么单独一步：build_variants.py 里 4K 分片的每个站都会挂站点级 jar（4K 专用
spider.jar），而玩偶哥哥是 csp_WoGGGuard，它的类在全局 fan.txt 的 guard 内核里
—— 挂上 spider.jar 反而 ClassNotFound，站直接废掉。所以在分片生成之后单独插：
去掉 jar、走全局 spider，并强制打开搜索，放在列表第一位。

每天运行；tvbox.json 里找不到该站时就不动 4k.json（线上保持上一版）。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tvbox.json"
DST = ROOT / "4k.json"

# 想置顶的首选站（按顺序排在最前）
PREFERRED = ["👽玩偶哥哥┃4K弹幕"]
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
    for n in PREFERRED:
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
        print("✗ 首选站一个都没找到，4k.json 保持原样")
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
    print("✓ 4k.json 首选站置顶：%s（共 %d 站）" % ("、".join(added), len(out["sites"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
