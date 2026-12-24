# 影视订阅地址（LibreTV、TVBox）· 自动更新

两个订阅文件，一个给电视 TVBox，一个给 LibreTV 网页端。**地址直接复制，不用改。**

---

## 📺 电视端：TVBox / FongMi / 影视仓

| 用途 | 订阅地址 | 特点 |
| --- | --- | --- |
| **主地址** | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 无缓存，改完立刻生效 |
| 备用① | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | CDN 加速，可能延迟几小时 |
| 备用② | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | 同上 |

109 个站点 + 16 个直播源。**首页最前面是 4K 层（39 个站）**，后面才是原有的 Guard 站与采集快线。

---

## 🔥 4K 层（首页置顶那一段）

首页第 2 个站往后，全是 4K：免扫 4K → 蓝光直连 → 4K 网盘分享 → 网盘直连 → 4K 原盘磁力。清单在 `.github/4k_sources.json`，来源是 `niubihu1/tvbox` 精选过来的，每条都做过兼容性核对。

这片区域和原来的站点**用的是两个不同的爬虫内核**，互不干扰：

| | 原来的 Guard 站 | 4K 层 |
| --- | --- | --- |
| 走哪个 jar | 全局 `spider`：`qist/tvbox/jar/fan.txt` | 每条自己带 `jar`：`qist/tvbox/jar/spider.jar` |
| 类名 | `csp_AppTTGuard` 这类 Guard 变体 | `csp_PanWebShare`、`csp_4KZhinan`、`csp_AiPan` 这类标准类 |
| 数量 | 70 个 | 39 个 |

技术上靠的是播放器的**站点级 jar**：FongMi 的 `Site.objectFrom()` 里一句 `if (site.jar.isEmpty()) site.jar = spider`，写了 jar 的站走自己的内核，没写的还是走 fan.txt。所以加 4K 站不用换全局 spider，老站一个都不受影响。

**两个要注意的地方：**

1. **网盘类 4K 站要先授权。** 点开首页的「🐯牛虎 ┃ 配置中心」，用手机对应网盘 App 扫码登录一次（阿里/夸克/UC），之后 4K 原画才有正片；不授权只能看到海报。标「免扫4K」的不用授权，开箱即播。
2. **`spider.jar` 得是播放器认的版本。** 站点级 jar 是 FongMi / 影视仓 / 月光宝盒 这类主流壳支持的写法；很老的盒子壳可能会忽略 `jar` 字段，那样这 39 个站会报错，其它站照旧能用。

想加减 4K 站：改 `.github/4k_sources.json` 的 `pick` 名单（只写站名，站点定义每次从上游取，站方换域名不用管）。名单里的站必须能在 `source` 那份配置里找到、且类名在 `allowlist_from` 的白名单里，否则构建时会被跳过并打印原因。不想用整层，把 `enabled` 改成 `false` 即可。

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

1. **跟上游** — `build_tvbox.py` 从 `qist/tvbox` 重新拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 直接返回 400）。最后再把 `.github/4k_sources.json` 的 4K 层插到首页——插之前会先拉 `qist` 那两份配置核对类名，这个 jar 里没有的类直接跳过，不会塞出死站。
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
