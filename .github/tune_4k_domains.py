#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""4K 镜像每日实测：按当天首包时间重排每个 4K 站的 ext.site，壳默认用第一个，
等于自动选最快的镜像；测不通的剔掉。

为什么不用写死的白名单：4K 网盘站每个都有好几个镜像，谁快谁慢天天在变，写死的
白名单过两天就成了假数据（2026-12-25 手工测过一轮，两天后闪电从 0.9s 变 6.4s）。

安全阀：只有当天测到 2 个以上可用镜像才动手。构建机在海外，国内网盘站常对它
503/超时，单个能通说明不了别的镜像死了，这时一律保持原样。

原则：只动 ext.site 的顺序和冗余，绝不删站、绝不动别的字段。
"""
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
FILES = ("tvbox.json", "newtv.json", "4k.json", "lite.json", "movie.json")
UA = "Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 Chrome/120 Mobile Safari/537.36"
GOOD = (200, 301, 302)
WEAK = (403, 401)
TIMEOUT = 6
TRIES = 2

# 认站用：站名带 4K、或解析类属于 4K 原盘/网盘分享的那几类
TARGET_APIS = {"csp_Pomo", "csp_PanWebShare", "csp_PanWebShareHJ", "csp_JianPian", "csp_Xunlei8"}
KNOWN = {"泡泡 | 4K", "闪电 | 4K", "蜡笔 | 4K", "颂歌 | 4K", "花卷 | 4K", "荐片 | 磁力", "快映 | 4K"}


def norm(u):
    return str(u).rstrip("/").lower()


def probe(url):
    """测一个镜像，返回 (等级, 首包秒)：0 可用 / 1 被挡 / None 不通。"""
    best = None
    kind = None
    for _ in range(TRIES):
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                code = r.getcode()
                try:
                    r.read(2048)
                except Exception:
                    pass
            k = 0 if code in GOOD else (1 if code in WEAK else None)
        except urllib.error.HTTPError as e:
            k = 0 if e.code in GOOD else (1 if e.code in WEAK else None)
        except Exception:
            k = None
        if k is not None:
            dt = time.time() - t0
            if best is None or dt < best:
                best, kind = dt, k
    return kind, best


def is_target(s):
    name = str(s.get("name", "")).strip()
    return ("4K" in name) or (str(s.get("api", "")) in TARGET_APIS) or (name in KNOWN)


def main():
    urls = set()
    cfgs = {}
    plan = []
    for f in FILES:
        p = ROOT / f
        if not p.exists():
            continue
        try:
            cfg = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            print("  [skip] %s 不是合法 JSON" % f)
            continue
        cfgs[f] = cfg
        for s in (cfg.get("sites") or []):
            if not is_target(s):
                continue
            ext = s.get("ext")
            if not isinstance(ext, dict):
                continue
            cur = ext.get("site")
            if isinstance(cur, str):
                cur = [cur]
            if not isinstance(cur, list) or not cur:
                continue
            plan.append((f, s, cur))
            urls.update(cur)

    if not urls:
        print("没有需要测的镜像，跳过")
        return 0

    t0 = time.time()
    result = {}
    with ThreadPoolExecutor(max_workers=10) as ex:
        for u, (k, dt) in zip(urls, ex.map(probe, urls)):
            result[norm(u)] = (k, dt)
    print("实测 %d 个镜像，耗时 %.1fs" % (len(urls), time.time() - t0))

    changed = {}
    for f, s, cur in plan:
        name = str(s.get("name", "")).strip()
        good, weak, dead = [], [], []
        for u in cur:
            k, dt = result.get(norm(u), (None, None))
            if k == 0:
                good.append((dt, u))
            elif k == 1:
                weak.append((dt, u))
            else:
                dead.append(u)
        good.sort()
        weak.sort()
        ok = len(good) + len(weak)

        if ok >= 2:
            keep = [u for _dt, u in good] + [u for _dt, u in weak]
            note = ("重排，剔死镜像 %d" % len(dead)) if dead else "重排"
        else:
            keep = cur
            note = "可用镜像不足 2 个，保持原样"

        if len(keep) != len(cur) or [norm(x) for x in keep] != [norm(x) for x in cur]:
            s["ext"]["site"] = keep
            changed.setdefault(f, []).append("%s(%s)" % (name, note))
        print("  %-16s %s  最快=%s" % (
            name, note,
            "%.2fs" % good[0][0] if good else ("%.2fs(挡)" % weak[0][0] if weak else "-")))

    for f, names in changed.items():
        (ROOT / f).write_text(json.dumps(cfgs[f], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("✓ %-12s 调整 %d 个站：%s" % (f, len(names), "、".join(names)))
    if not changed:
        print("✓ 所有 4K 镜像都在线且已是快慢顺序，无需改动")
    return 0


if __name__ == "__main__":
    sys.exit(main())
