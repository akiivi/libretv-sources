#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给「只认官方 guard 指纹」的壳出一份兼容分片。

背景（2026-12-25 电视实测）：
  玩偶哥哥系（NewTV2 5.8.x）聚合搜索页空白，换回官方 0821.json 立即正常。
  逐项对过后发现两份配置只差在全局 spider 声明的 md5：
    官方 0821： ./jar/fan.txt;md5;59126ce800be5972d1d4864b024aaabb
    我们重建后： .../fan.txt;md5;f78e7f35f6e342f27de9e855799248bd（文件真实 md5）
  这类壳只认固定的 jar 指纹，指纹不对就不加载 guard 内核，所有 csp_ 站
  连类都创建不出来，搜索页一面白。

所以本分片做三件事：
  1) spider 仍指向自己的 fork（上游删库不影响），但声明官方那份指纹；
  2) 摘掉站点级 jar，回到“全局一个 jar”的形态；
  3) 其它（sites / lives / wallpaper）原样带走，一个字段不改。

数量守门：少于 55 站不写，线上保持上一版。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tvbox.json"
OUT = ROOT / "newtv.json"
MIN_SITES = 55

# 官方 0821.json 声明的 jar 指纹：这类 guard 壳认的就是这个值
GUARD_MD5 = "59126ce800be5972d1d4864b024aaabb"
FAN_URL = ("https://gh-proxy.com/https://raw.githubusercontent.com/"
           "akiivi/tvbox/master/jar/fan.txt")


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
    for k in ("lives", "wallpaper", "flags", "logo", "notice"):
        if main_cfg.get(k):
            out[k] = main_cfg[k]
    out["spider"] = FAN_URL + ";md5;" + GUARD_MD5
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n",
                   encoding="utf-8")
    print("✓ newtv.json：%d 站（无站点级 jar / spider 声明官方 guard 指纹）" % len(sites))
    return 0


if __name__ == "__main__":
    sys.exit(main())
