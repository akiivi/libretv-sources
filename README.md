# 自用播放源

两个订阅文件，一个给电视 TVBox，一个给 LibreTV 网页端。**地址直接复制，不用改。**

---

## 📺 电视端：TVBox / FongMi / 影视仓

| 用途 | 订阅地址 |
| --- | --- |
| **主地址** | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` |
| 备用① | `https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` |
| 备用② | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` |

76 个站点 + 16 个直播源，含玩偶哥哥、聚玩盒子等 4K 弹幕类 spider 站。

---

## 💻 网页端：LibreTV

| 用途 | 订阅地址 |
| --- | --- |
| **主地址** | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| 备用① | `https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| 备用② | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |

登录密码：`012011`

---

## ⚠️ 使用注意

1. **两个地址不能混用。** LibreTV 读不了 `tvbox.json`，TVBox 也读不了 `libretv-sources.json`。
2. **`fastly` 节点缓存更新慢**，改完源可能几小时才生效。改完想立刻生效，用 `gcore` 或 `testingcf`。
3. 想强制刷新缓存，浏览器打开：`https://purge.jsdelivr.net/gh/akiivi/libretv-sources@main/文件名`

---

## 为什么必须是两个文件

| | LibreTV | TVBox |
| --- | --- | --- |
| 认的格式 | 首果 CMS 采集接口 | sites / lives / spider |
| 能不能跑 spider 站 | **不能**，没有 Java 解析引擎 | 能 |
| 实际能用的站 | 只有采集站，画质天花板 720P | 全部，含 4K 弹幕站 |

LibreTV 是浏览器里跑的（hls.js 软解），TVBox 是安卓原生播放器（硬解，支持 H.265）。所以电视端那份才能出 4K。

---

## 自动维护（每天北京时间 03:00）

`.github/workflows/daily.yml` 跑三步，跑完自动提交：

1. **跟上游** — `build_tvbox.py` 从 `qist/tvbox` 重新拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 直接返回 400）。
2. **剔死源** — `check_sources.py` 每条试 2 轮，**连续 3 天不通才剔除**；剔除的进观察名单，每天继续探，一恢复自动加回来。记账在 `.github/health.json`。
3. **补新源** — `discover_sources.py` 从 5 个公开源清单收集候选，按「域名 + 路径」去重（忽略 http/https、`api.php`、`/at/json` 这些差异），测活通过的才收，总量封顶 90。

只做第 2 步会越剔越空，所以第 3 步是必须的。

---

## 源会死，这套机制管什么

采集站本来就三五天换一次域名，没有哪份清单是永久的。

- **已经收录的站**：地址直连站方域名（如 `api.ffzyapi.com`），**不经过任何仓库中转**。上游清单仓库停更，不影响你正在看的站。
- **发现新站**：这一步需要线索，用的是几个公开清单仓库。它们停更只影响「还能不能发现新站」，不影响存量。而且我手动加一条也只要一分钟。

想加站直接改 `libretv-sources.json` 的 `sources` 数组，或者开个 Issue 把地址发我。
