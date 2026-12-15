# 影视订阅地址（LibreTV、TVBox）· 自动更新

两个订阅文件，一个给电视 TVBox，一个给 LibreTV 网页端。**地址直接复制，不用改。**

---

## 📺 电视端：TVBox / FongMi / 影视仓

| 用途 | 订阅地址 | 特点 |
| --- | --- | --- |
| **主地址** | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 无缓存，改完立刻生效 |
| 备用① | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | CDN 加速，可能延迟几小时 |
| 备用② | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | 同上 |

76 个站点 + 16 个直播源，含玩偶哥哥、聚玩盒子等 4K 弹幕类 spider 站。

---

## 💻 网页端：LibreTV

| 用途 | 订阅地址 | 特点 |
| --- | --- | --- |
| **主地址** | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | CDN 稳，可能延迟几小时 |
| 备用① | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/libretv-sources.json` | 无缓存最新，偶尔慢可能超时 |
| 备用② | `https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | CDN 备胎 |

登录密码不写在公开页面，私下保存。

---

## ⚠️ 使用注意

1. **两个地址不能混用。** LibreTV 读不了 `tvbox.json`，TVBox 也读不了 `libretv-sources.json`。
2. **jsDelivr 的 `@main` 有缓存**，最长可能压 12 小时。所以 TVBox 那份主地址用 `gh-proxy` 直连，永远是最新的；LibreTV 因为内置超时只有 8 秒，`gh-proxy` 偶尔会超时，所以主地址给了 CDN。
3. 想强制刷新 CDN 缓存，浏览器打开：`https://purge.jsdelivr.net/gh/akiivi/libretv-sources@main/文件名`

---

## 为什么必须是两个文件

| | LibreTV | TVBox |
| --- | --- | --- |
| 认的格式 | 首果 CMS 采集接口 | sites / lives / spider |
| 能跑 spider 站吗 | **不能**，没有 Java 解析引擎 | 能 |
| 实际能用的站 | 只有采集站，画质天花板 720P | 全部，含 4K 弹幕站 |

LibreTV 是浏览器里跑的（hls.js 软解），TVBox 是安卓原生播放器（硬解，支持 H.265）。所以电视端那份才能出 4K。

---

## 自动维护（每天北京时间 03:00，也支持手动触发）

`.github/workflows/daily.yml` 跑三步，跑完自动提交：

1. **跟上游** — `build_tvbox.py` 从 `qist/tvbox` 重新拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 直接返回 400）。
2. **剔死源** — `check_sources.py` 每条试 2 轮，**连续 3 天不通才剔除**；剔除的进观察名单，每天继续探，一恢复自动加回来。记账在 `.github/health.json`。
3. **补新源** — `discover_sources.py` 从 5 个公开源清单收集候选，按「域名 + 路径」去重（忽略 http/https、`api.php`、`/at/json` 这些差异），测活通过的才收，总量封顶 90。

只做第 2 步会越剔越空，所以第 3 步是必须的。

---

## 关于「依赖别人的仓库」

分两层看，很多人在这里搞混：

- **你实际在看的站**：订阅文件里每条地址都直连站方域名（比如 `api.ffzyapi.com`），**不经过任何人的仓库**。别人的仓库停更，不影响你已经在看的站。
- **发现新站**：这一步需要线索，用的是几个公开清单仓库。它们停更是「发现不到新站」，不是「看不了」。

采集站没有官方目录、也不发公告，所以「完全脱离索引、只连站方」这件事在发现环节做不到。能做的就是把线索渠道分散到多个仓库，一个停更不影响其它，并且随时可以手工加一条。

想加站直接改 `libretv-sources.json` 的 `sources` 数组，或者开个 Issue 把地址发我。
