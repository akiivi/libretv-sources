# 影视订阅地址（LibreTV、TVBox）· 自动更新

两个订阅文件，一个给电视 TVBox，一个给 LibreTV 网页端。**地址直接复制，不用改。**

---

## 📺 电视端：TVBox / FongMi / 影视仓

| 用途 | 订阅地址 | 实测（2026-12-24 家宽） |
| --- | --- | --- |
| **主地址** | `https://gh-proxy.org/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 0.87s / 20.6KB，无缓存，改完立刻生效 |
| 备用① | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | 200 / 0.38s，最快，但 CDN 可能延迟几小时 |
| 备用② | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | 200 / 3.07s，同上会延迟 |

83 个站点 + 16 个直播源 = 原有采集/spider 站 70 个 + **13 个真 4K 层**（网盘原盘、网盘直连、磁力，能出单片 20G+ 那一类）。

> ⚠️ 旧的 `gh-proxy.com` 那条别用：它会缓存旧版本，实测拿到的是上一版的 109 站（31.7KB）而不是最新的 83 站（20.6KB）。换成上面的 `gh-proxy.org` 同路径就没这个问题。

---

## 🔥 4K 层：只留真 4K 网盘（13 个站）

2026-12-24 在家庭宽带全量实测了上一版塞进去的 39 个 4K 站，砍到 13 个。三条判据，缺一就删：

1. **能连通** — 至少一个镜像返回 200/301/302；全镜像连不上、或全 403 取不到内容的，算死站。
2. **够快** — 各镜像里最快的一次首页首包（TTFB）要 ≤ 1 秒。
3. **是真 4K** — 只认网盘分享、4K 原盘下载站、网盘直连（阿里/夸克/UC/百度/迅雷官方 API）、磁力检索这几类，它们才会出现单片 20G+ 的原盘/Remux。在线 CMS、App 采集、标「免扫4K」的那批，4K 多是 1080p 拉升或低码率重编码，一律当假 4K 删掉。

| 分组 | 站点 | 类型 | 最快首包 |
| --- | --- | --- | --- |
| 授权入口 | 🐯牛虎 ┃ 配置中心 | 网盘扫码授权 | — |
| 原盘下载 | 泡泡 \| 4K | 4K 原盘站（含网盘栏目） | 0.24s |
| 网盘分享 | 闪电 \| 4K、蜡笔 \| 4K、颂歌 \| 4K、花卷 \| 4K | 网盘分享检索 | 0.23s / 0.49s / 0.60s / 0.76s |
| 网盘直连 | 阿里 \| 云盘、夸父 \| 网盘、UC \| 网盘、千度 \| 云盘、疾雷 \| 云盘 | 播自己网盘里的原盘 | 官方 API，不依赖自建站 |
| 磁力 | 荐片 \| 磁力、疾雷吧 \| 磁力 | 4K Remux 种子检索 | 0.24s / 0.36s |

> 逐站实测数据（含删掉的 26 个及原因）在 [`.github/4k_audit.json`](.github/4k_audit.json)，想加回来改 [`.github/4k_sources.json`](.github/4k_sources.json) 的 `pick` 数组即可。

**两条使用前提：**

- 网盘分享和网盘直连那 10 个站，要先在「🐯牛虎 ┃ 配置中心」用手机网盘 App 扫码授权一次，否则只有海报没有正片。
- 电视盒子的解码器要吃得下 H.265 + 高码率；20G+ 的原盘走网盘直链，家里带宽不够会卡，这是带宽问题不是源的问题。

---

## 💻 网页端：LibreTV

| 用途 | 订阅地址 | 实测（2026-12-24 家宽） |
| --- | --- | --- |
| **主地址** | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | 200 / 0.92s / 7.9KB 完整 |
| 备用① | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | 200 / 0.48s，最快 |
| 备用② | `https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | 200 / 1.08s |

> LibreTV 不要用 gh-proxy 类加速：实测会被截断（7778B，只有完整文件的 99%），LibreTV 内置超时又只有 8 秒，拉不全就是白名单解析失败。

登录密码不写在公开页面，私下保存。

---

## ⚠️ 使用注意

1. **两个地址不能混用。** LibreTV 读不了 `tvbox.json`，TVBox 也读不了 `libretv-sources.json`。
2. **jsDelivr 的 `@main` 有缓存**，最长可能压 12 小时；想要“改完立刻生效”用 gh-proxy.org 那条。
3. 想强制刷新 CDN 缓存，浏览器打开：`https://purge.jsdelivr.net/gh/akiivi/libretv-sources@main/文件名`

---

## 为什么必须是两个文件

| | LibreTV | TVBox |
| --- | --- | --- |
| 认的格式 | 首果 CMS 采集接口 | sites / lives / spider |
| 能跑 spider 站吗 | **不能**，没有 Java 解析引擎 | 能 |
| 实际能用的站 | 只有采集站，画质天花板 720P | 全部，含 4K 原盘/网盘 |

LibreTV 是浏览器里跑的（hls.js 软解），TVBox 是安卓原生播放器（硬解，支持 H.265）。所以电视端那份才能出 4K。

---

## 自动维护（每天北京时间 03:00，也支持手动触发）

`.github/workflows/daily.yml` 跑三步，跑完自动提交：

1. **跟上游** — `build_tvbox.py` 从 `qist/tvbox` 重新拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 直接返回 400）；再按 `.github/4k_sources.json` 把 4K 层插到首页最前。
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
