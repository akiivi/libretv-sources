#!/usr/bin/env python3
"""自动找新源：从几个公开的源清单仓库收集候选，测活后并入 libretv-sources.json。

为什么需要它：check_sources.py 只做减法，源一个个死掉、列表迟早清空。
这个脚本做加法，每天补一批新的活源进来；但只补缺不扩量——有 pruned 黑名单不回头，
总量封顶 26 条，宁缺毋滥。

三条防呆：
1. 已经在订阅里的、health.json 里失败过的、pruned_sources.json 里被家庭网络判死的，都不再重复加
2. 必须真的能搜出结果（复用 check_sources 的判定）才收
3. 总量封顶（补缺不扩量），不会无限膨胀
"""
import json, os, re, sys, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_sources import FILE, HEALTH, STRIKES, check_vod, probe, load_pruned

RAW = "https://raw.githubusercontent.com/{repo}/{branch}/{path}"
PROXY = "https://gh-proxy.com/https://raw.githubusercontent.com/{repo}/{branch}/{path}"

# 已验证可用的公开源清单（2026-12 实测路径）
CANDIDATES = [
    ("haojun19980728-prog/libretv-source-list", "main", "libretv-sources.json"),
    ("erxuw196/libretv-sources", "main", "libretv-sources.json"),
    ("rss1126/libretv-sources", "main", "libretv-sources.json"),
    ("ljfbin2/tv-sources", "main", "sources.json"),
    ("jwscankuLv/LibreTV-sources", "main", "hd-sources.json"),
    ("notoccupy2023-design/pingu-libretv-sources", "main", "libretv-sources.json"),
    ("89170943hk/libretv-sources", "main", "sources.json"),
    ("yrytm1/libretv-sources", "main", "libretv-sources.json"),
]

MAX_TOTAL = 26     # 2026-12-29 家庭网络实测：21 条保留，另新增 5 条直连达标的源
UA = "Mozilla/5.0 (compatible; libretv-discovery/1.0)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read().decode("utf-8", "ignore"))


def load(repo, branch, path):
    for tpl in (RAW, PROXY):
        try:
            return fetch(tpl.format(repo=repo, branch=branch, path=path))
        except Exception:
            continue
    return None


EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u2190-\u21FF\u2700-\u27bf]+")


def unwrap(url):
    """把别人加的代理包装拆掉，直接用站方原始地址，少一次中转。"""
    if "?url=" in url:
        inner = url.split("?url=", 1)[1]
        inner = urllib.parse.unquote(inner)
        if inner.startswith(("http://", "https://")):
            return inner
    return url


def key_of(url):
    """判断重复用的指纹：忽略协议、www、结尾斜杠，只看域名+路径。"""
    u = unwrap(url).strip()
    parts = urllib.parse.urlsplit(u if "//" in u else "http://" + u)
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path.replace("/api.php/", "/")
    path = re.sub(r"/at/(json|xml)$", "", path)
    return (host + path.rstrip("/")).lower()


def clean_name(name, url):
    n = EMOJI.sub("", name or "").strip(" -_|｜·.")
    return (n or key_of(url))[:20]


def harvest(data):
    """兼容三种清单格式，只取点播项。"""
    items = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        if isinstance(data.get("sources"), list):
            items = data["sources"]
        elif isinstance(data.get("sites"), list):
            # TVBox 格式里只有直连采集站（type 0/1）能被 LibreTV 用，spider 跳过
            items = [s for s in data["sites"] if str(s.get("type", "1")) in ("0", "1")]
    out = []
    for it in items:
        if not isinstance(it, dict):
            continue
        url = it.get("url") or it.get("api")
        name = (it.get("name") or url or "").strip()
        if not isinstance(url, str) or not url.startswith(("http://", "https://")):
            continue
        url = unwrap(url)
        if not any(k in url for k in ("api.php", "provide/vod", "apijson")):
            continue
        out.append({"name": clean_name(name, url), "url": url.rstrip("/")})
    return out


def main():
    cfg = json.load(open(FILE, encoding="utf-8"))
    health = json.load(open(HEALTH, encoding="utf-8")) if os.path.exists(HEALTH) else {}
    pruned = load_pruned()
    known = {key_of(s["url"]) for s in cfg.get("sources", [])}
    known |= {key_of(u) for u in health}
    known |= {key_of(u) for u in pruned}

    pool, seen = [], set(known)
    for repo, branch, path in CANDIDATES:
        data = load(repo, branch, path)
        if data is None:
            print(f"  跳过 {repo}（拉不到）")
            continue
        got = 0
        for it in harvest(data):
            k = key_of(it["url"])
            if k in seen:
                continue
            seen.add(k)
            pool.append(it)
            got += 1
        print(f"  {repo}: 新候选 {got} 条")

    if not pool:
        print("没有新候选")
        return 0

    ok = probe(pool, check_vod)
    alive = [s for s, v in zip(pool, ok) if v]
    print(f"候选 {len(pool)} 条，测活通过 {len(alive)} 条")

    room = MAX_TOTAL - len(cfg.get("sources", []))
    if room <= 0:
        print(f"已有源已达上限 {MAX_TOTAL}，本次只记录不添加")
        return 0
    added = alive[:room]
    if not added:
        print("没有可加的活源")
        return 0

    for s in added:
        cfg["sources"].append(s)
        print(f"  + {s['name']}  {s['url']}")

    import datetime
    cfg["snapshotDate"] = datetime.date.today().isoformat()
    with open(FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"新增 {len(added)} 条，当前共 {len(cfg['sources'])} 个点播源")
    return 0


if __name__ == "__main__":
    sys.exit(main())
