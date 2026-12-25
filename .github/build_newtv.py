#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给「只认全局 spider 那一个 jar」的壳出一份兼容分片。

为什么单独出一个文件：
  玩偶哥哥系（NewTV2 5.8.x 这类 guard 壳）做聚合搜索时，只要某个站点挂的
  站点级 jar（4K 专用 spider.jar）加载失败，整个搜索结果页会空白，几十秒后
  自己弹回搜索页 —— 2026-12-25 电视端实测就是这个现象（主仓 83 站全空白，
  换成上游 0821.json 立刻正常）。
  把站点级 jar 摘掉后，这些站全部回落到全局 spider（jar/fan.txt 的 guard 内核），
  搜索恢复正常；代价只是「4K 专用 jar 的那 13 个站不进这个壳」，主仓和其它
  分片完全不受影响（FongMi 等能加载站点级 jar 的壳继续用 tvbox.json / 4k.json）。

产物 newtv.json = 主仓里「没有站点级 jar」的站 + 直播 + spider，站点定义一字不改。
数量守门：少于 55 站不写，线上保持上一版。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tvbox.json"
OUT = ROOT / "newtv.json"
MIN_SITES = 55


def main():
    if not SRC.exists():
        print("✗ 找不到 tvbox.json，跳过")
        return 0
    main_cfg = json.loads(SRC.read_text(encoding="utf-8"))
    sites = [s for s in (main_cfg.get("sites") or []) if not s.get("jar")]
    if len(sites) < MIN_SITES:
        print("✗ 兼容分片只有 %d 站（门槛 %d），本次不写，线上保持上一版" % (len(sites), MIN_SITES),
              file=sys.stderr)
        return 0
    out = {"name": "AKIIVI-NEWTV", "sites": sites}
    for k in ("lives", "spider", "wallpaper", "flags", "logo", "notice"):
        if main_cfg.get(k):
            out[k] = main_cfg[k]
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n",
                   encoding="utf-8")
    print("✓ newtv.json：%d 站（无站点级 jar，给只认全局 spider 的壳）" % len(sites))
    return 0


if __name__ == "__main__":
    sys.exit(main())
