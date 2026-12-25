#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成对外状态页：status.json（机器可读）+ badge.json（shields 徽章）+ README 状态块。

数据全部来自仓库里的产物和记账文件，不做任何联网探测：
  tvbox.json / 4k.json / movie.json / multi.json / libretv-sources.json
  .github/health.json（每条失败了几次）/ .github/publish.json（阈值）

所以状态页说的是「构建结果对不对」，不是「站方此刻快不快」——后者是站方的事，
放在这里只会变成一条每天都在变的假指标。
"""

import datetime
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CST = datetime.timezone(datetime.timedelta(hours=8))

STATUS_START = "<!-- STATUS_START -->"
STATUS_END = "<!-- STATUS_END -->"


def load(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:
        return default


def main():
    tvbox = load(ROOT / "tvbox.json") or {}
    fourk = load(ROOT / "4k.json") or {}
    movie = load(ROOT / "movie.json") or {}
    multi = load(ROOT / "multi.json") or {}
    libretv = load(ROOT / "libretv-sources.json") or {}
    health = load(ROOT / ".github" / "health.json") or {}
    pub = load(ROOT / ".github" / "publish.json") or {}

    sites = tvbox.get("sites") or []
    if not sites:
        print("✗ tvbox.json 没有 sites，状态页不更新", file=sys.stderr)
        return 0

    min_sites = int(pub.get("min_sites", 60))
    min_4k = int(pub.get("min_4k", 11))

    n_sites = len(sites)
    n_lives = len(tvbox.get("lives") or [])
    n_jar = sum(1 for s in sites if s.get("jar"))
    n_search = sum(1 for s in sites if s.get("searchable") == 1)
    n_4k = len(fourk.get("sites") or [])
    n_movie = len(movie.get("sites") or [])
    n_libretv = len(libretv.get("sources") or [])
    quarantined = sum(1 for v in health.values() if isinstance(v, dict) and int(v.get("fail", 0)) >= 3)

    ok = n_sites >= min_sites and n_4k >= min_4k
    now = datetime.datetime.now(CST)

    summary = f"{n_sites} 站 · 4K {n_4k} · 可搜 {n_search}"

    status = {
        "updated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
        "timezone": "Asia/Shanghai",
        "ok": ok,
        "summary": summary,
        "tvbox": {
            "sites": n_sites,
            "lives": n_lives,
            "jar_sites": n_jar,
            "searchable": n_search,
            "fourk": n_4k,
            "movie": n_movie,
            "min_sites": min_sites,
            "min_4k": min_4k,
        },
        "libretv": {"sources": n_libretv},
        "quarantined": quarantined,
        "shards": [u.get("name") for u in (multi.get("urls") or [])],
        "_说明": "ok = 站点数与 4K 数都过 publish.json 的门槛；quarantined = 连续 3 天不通、已移出订阅的源数量。",
    }
    (ROOT / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    badge = {
        "schemaVersion": 1,
        "label": "TVBox 订阅",
        "message": summary if ok else "构建异常",
        "color": "brightgreen" if ok else "orange",
    }
    (ROOT / "badge.json").write_text(json.dumps(badge, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # ---- README 状态块 ----
    readme_path = ROOT / "README.md"
    if readme_path.exists():
        readme = readme_path.read_text(encoding="utf-8")
        flag = "✅ 正常" if ok else "⚠️ 构建未达标（线上仍是上一版）"
        block = "\n".join([
            f"> 🕒 **最近一次构建**：{now.strftime('%Y-%m-%d %H:%M')}（北京时间） · 状态：{flag}",
            "",
            "| 项目 | 数量 | 说明 |",
            "| --- | --- | --- |",
            f"| 主仓站点 | **{n_sites}** | 门槛 ≥ {min_sites} |",
            f"| 其中 4K 站 | **{n_4k}** | 门槛 ≥ {min_4k}，只算真 4K 网盘/磁力 |",
            f"| 参与搜索 | **{n_search}** | 附属站（直播/听书/少儿/动漫）退搜，站还在、点得开 |",
            f"| 站点级 jar | **{n_jar}** | 指自己的 fork `akiivi/tvbox` |",
            f"| 直播源 | **{n_lives}** | 跟 tvbox.json 同步刷新 |",
            f"| 4K 专线 | **{n_4k}** | `4k.json` |",
            f"| 电影专线 | **{n_movie}** | `movie.json`（4K + 电影采集） |",
            f"| LibreTV 源 | **{n_libretv}** | `libretv-sources.json` |",
            f"| 观察名单 | **{quarantined}** | 连续 3 天不通、已移出，恢复自动加回 |",
            "",
            "机器可读：`status.json` · 徽章：`badge.json`（shields.io endpoint）",
        ])

        if STATUS_START in readme and STATUS_END in readme:
            head, rest = readme.split(STATUS_START, 1)
            _, tail = rest.split(STATUS_END, 1)
            new = f"{head}{STATUS_START}\n{block}\n{STATUS_END}{tail}"
        else:
            # 第一次跑：README 里还没有这个章节，插在第一个二级标题之前
            section = "\n".join([
                "## 📊 现在什么状态",
                "",
                "![订阅状态](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fakiivi%2Flibretv-sources%2Fmain%2Fbadge.json)",
                "",
                STATUS_START,
                block,
                STATUS_END,
                "",
                "上面这张表每次构建自动重写（`.github/build_status.py`），数字取自构建产物本身，不是手填的。"
                "同一份数据还有机器可读版 `status.json`，徽章读的是 `badge.json`。它说明的是「这次构建出来的订阅完不完整」，"
                "**不是**「某个站方此刻快不快」——站方速度天天变，放进状态页只会变成假指标。",
                "",
                "---",
                "",
                "",
            ])
            idx = readme.find("\n## ")
            if idx < 0:
                readme = readme.rstrip() + "\n\n---\n\n" + section
            else:
                readme = readme[:idx + 1] + section + readme[idx + 1:]
            new = readme

        if new != readme_path.read_text(encoding="utf-8"):
            readme_path.write_text(new, encoding="utf-8")
            print("✓ README 状态块已刷新")

    print(f"✓ status.json / badge.json：{summary}，4K {n_4k}，观察名单 {quarantined}，ok={ok}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
