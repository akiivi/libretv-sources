#!/usr/bin/env python3
"""LibreTV 源每日测活。

逻辑
- 点播源：GET <url>?ac=videolist&wd=测试，200 且 JSON 含 list（首果CMS 标准）
- 直播源：GET 200 且首行 #EXTM3U
- 每条最多试 2 轮（间隔 3s），并发 6，防瞬时 503 / 限流误判
- 失败不清零：记在 .github/health.json，连续失败累计到 3 次才从订阅里剔除
  （所以一次网络抖动或片方临时维护不会把源删掉，回来一次就复位）
"""
import json, os, sys, time, datetime, urllib.parse, urllib.request, concurrent.futures

FILE = "libretv-sources.json"
HEALTH = ".github/health.json"
UA = "Mozilla/5.0 (compatible; LibreTV-source-checker/1.0)"
TIMEOUT = 15
ATTEMPTS_GAP = 3
WORKERS = 6
STRIKES = 3
KW = urllib.parse.quote("测试")


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return r.status, r.read()


def search_url(raw):
    base = raw.strip()
    for suffix in ("/at/xml", "/at/json"):
        if base.endswith(suffix):
            base = base[: -len(suffix)]
    if base.endswith(".php") or base.endswith(".php5"):
        return base + "?ac=videolist&wd=" + KW
    return base.rstrip("/") + "/?ac=videolist&wd=" + KW


def check_vod(src):
    try:
        status, body = get(search_url(src["url"]))
        if status != 200 or body.lstrip()[:1] not in (b"{", b"["):
            return False
        return "list" in json.loads(body.decode("utf-8", "ignore"))
    except Exception:
        return False


def check_live(src):
    try:
        status, body = get(src["url"])
        return status == 200 and body.lstrip()[:7] == b"#EXTM3U"
    except Exception:
        return False


def probe(items, fn):
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
        ok = list(ex.map(fn, items))
    bad = [i for i, v in enumerate(ok) if not v]
    if bad:
        print(f"  第一轮失败 {len(bad)} 条，等 {ATTEMPTS_GAP}s 重试…")
        time.sleep(ATTEMPTS_GAP)
        with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ex:
            again = list(ex.map(fn, [items[i] for i in bad]))
        for i, v in zip(bad, again):
            ok[i] = v
    return ok


def main():
    cfg = json.load(open(FILE, encoding="utf-8"))
    health = json.load(open(HEALTH, encoding="utf-8")) if os.path.exists(HEALTH) else {}
    today = datetime.date.today().isoformat()

    old_vod = cfg.get("sources", [])
    old_live = cfg.get("liveSources", [])
    vod_ok = probe(old_vod, check_vod) if old_vod else []
    live_ok = probe(old_live, check_live) if old_live else []

    def apply(items, oks, kind):
        keep, dropped = [], []
        for s, ok in zip(items, oks):
            key = s["url"]
            rec = health.get(key, {})
            if ok:
                health.pop(key, None)
                keep.append(s)
            else:
                fail = rec.get("fail", 0) + 1
                health[key] = {"name": s["name"], "fail": fail, "kind": kind, "last_seen": today}
                if fail >= STRIKES:
                    dropped.append(s["name"])
                else:
                    keep.append(s)
                    print(f"  ⚠ {s['name']} 失败 {fail}/{STRIKES}，暂时保留")
        return keep, dropped

    new_vod, drop_v = apply(old_vod, vod_ok, "vod")
    new_live, drop_l = apply(old_live, live_ok, "live")
    print(f"点播 {len(old_vod)} -> {len(new_vod)}" + (f"  剔除: {drop_v}" if drop_v else ""))
    print(f"直播 {len(old_live)} -> {len(new_live)}" + (f"  剔除: {drop_l}" if drop_l else ""))

    # 观察名单：已剔除的源每天继续探，恢复了就加回来
    benched = [v for v in health.values() if v.get("fail", 0) >= STRIKES]
    revived = []
    if benched:
        res = probe(benched, check_vod)
        for rec, ok in zip(benched, res):
            if not ok:
                continue
            key = next((k for k, v in health.items() if v is rec), None)
            item = {"name": rec["name"], "url": key}
            if rec.get("kind") == "live":
                new_live.append(item)
            else:
                new_vod.append(item)
            health.pop(key, None)
            revived.append(rec["name"])
        if revived:
            print(f"  ♻ 已恢复并加回: {revived}")

    if drop_v or drop_l or revived:
        cfg["sources"] = new_vod
        cfg["liveSources"] = new_live
        cfg["snapshotDate"] = today
        with open(FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=1)
            f.write("\n")

    with open(HEALTH, "w", encoding="utf-8") as f:
        json.dump(health, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")
    print(f"观察名单 {len([v for v in health.values() if v.get('fail', 0) >= STRIKES])} 条")
    return 0


if __name__ == "__main__":
    sys.exit(main())
