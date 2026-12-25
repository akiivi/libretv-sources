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

原则（用户 2026-12-25 明确要求）：
  任何调整都必须在“原来能用的基础”上做加法，绝不允许把原有站弄少。
  所以本分片不再筛掉带站点级 jar 的站（旧版摘了 13 个，结果 NewTV2 搜出来
  的东西明显变少），而是全部保留，只把每个站的 jar 字段去掉，回到
  “全局一个 jar”形态 —— 这也正是官方 0821 的真实形态（官方 0 个站点级 jar）。

所以本分片做三件事：
  1) spider 仍指向自己的 fork（上游删库不影响），但声明官方那份指纹；
  2) 去掉站点级 jar（不删站），全部走全局 fan.txt 内核；
  3) 其它（sites / lives / wallpaper）原样带走，一个字段不改。

数量守门：少于 75 站不写（官方 0821 是 77 站，我们是 83 站），
线上保持上一版，不会因为上游抽风把分片写成残缺版。
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "tvbox.json"
OUT = ROOT / "newtv.json"
MIN_SITES = 75

# 官方 0821.json 声明的 jar 指纹：这类 guard 壳认的就是这个值
GUARD_MD5 = "59126ce800be5972d1d4864b024aaabb"
FAN_URL = ("https://gh-proxy.com/https://raw.githubusercontent.com/"
           "akiivi/tvbox/master/jar/fan.txt")


def main():
    if not SRC.exists():
        print("✗ 找不到 tvbox.json，跳过")
        return 0
    main_cfg = json.loads(SRC.read_text(encoding="utf-8"))
    sites = []
    dropped_jar = 0
    for s in (main_cfg.get("sites") or []):
        t = dict(s)
        if t.pop("jar", None):
            dropped_jar += 1
        sites.append(t)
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
    print("✓ newtv.json：%d 站全保留（仅去掉 %d 个站点级 jar / spider 声明官方指纹）"
          % (len(sites), dropped_jar))
    return 0


if __name__ == "__main__":
    sys.exit(main())
