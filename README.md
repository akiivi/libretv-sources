# 影视订阅地址（TVBox / FongMi / NewTV2 / LibreTV）· 每天自动更新

一条主地址管全部，几条分片管“只看 4K”“只看电影”，外加 LibreTV 网页版。**地址照抄，不用改。**

---

## 📊 现在什么状态

![订阅状态](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fakiivi%2Flibretv-sources%2Fmain%2Fbadge.json)

<!-- STATUS_START -->
> 🕒 **最近一次构建**：2026-12-25 16:08（北京时间） · 状态：✅ 正常

| 项目 | 数量 | 说明 |
| --- | --- | --- |
| 主仓站点 | **83** | 门槛 ≥ 60 |
| 其中 4K 站 | **17** | 门槛 ≥ 11，只算真 4K 网盘/磁力 |
| 参与搜索 | **42** | 附属站（直播/听书/少儿/动漫）退搜，站还在、点得开 |
| 站点级 jar | **0** | 指自己的 fork `akiivi/tvbox` |
| 直播源 | **16** | 跟 tvbox.json 同步刷新 |
| 4K 专线 | **17** | `4k.json` |
| 电影专线 | **54** | `movie.json`（4K + 电影采集） |
| LibreTV 源 | **74** | `libretv-sources.json` |
| 观察名单 | **4** | 连续 3 天不通、已移出，恢复自动加回 |

机器可读：`status.json` · 徽章：`badge.json`（shields.io endpoint）
<!-- STATUS_END -->

上面这张表每次构建由 `.github/build_status.py` 自动重写，数字取自产物本身。它说明“这次构建出来的订阅完不完整”，**不是**“某个站方此刻快不快”——站方速度天天变，写进状态页只会变成假指标。

---

## 🔗 所有地址，一张表

| 给谁 | 填什么 | 地址 | 实测 |
| --- | --- | --- | --- |
| **TV 主地址**（首选） | 配置/接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 0.84s / 36.3KB |
| TV 备用① | 配置/接口 | `https://ghproxy.net/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 0.93s |
| TV 备用② | 配置/接口 | `https://gh-proxy.org/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 2.71s，**有缓存** |
| 多仓（壳内切线路） | 配置/接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/multi.json` | 200 / 0.86s / 1KB |
| **4K 电影专线** | 配置/接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/4k.json` | 200 / 0.81s / 18.1KB |
| 电影专线 | 配置/接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/movie.json` | 54 站 |
| 轻量线 | 配置/接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/lite.json` | 11 站 |
| 备用同名副本 | 配置/接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/newtv.json` | 与主仓内容一致 |
| 电视直播 | 直播/直播源 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/tvbox/master/list.txt` | txt，3 个分组 |
| 电台广播 | 直播/直播源 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/tvbox/master/radio.txt` | txt，6 个分组 |
| **LibreTV 网页** | 订阅源 | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | 200 / 0.92s |
| LibreTV 备用 | 订阅源 | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` | 200 / 0.48s |

> ⚠️ **jsDelivr 有缓存**：`fastly.jsdelivr.net` 现在拉到的还是旧版（21.5KB），主地址已经是 36.3KB 的新形态。改完想立刻生效，用 gh-proxy.com 那条；要强制刷 jsDelivr，打开 `https://purge.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json`。

---

## 📺 两个电视壳子怎么填（分工方式）

家里两个壳，共用一份订阅就行，不用各配一套：

| 壳 | 定位 | 填哪条 | 为什么 |
| --- | --- | --- | --- |
| **FongMi**（5.9.8） | 看电影专用 | `4k.json` | 15 站全是网盘原盘 + 磁力 Remux，搜出来就是 20G+ 那一类，不受采集站刷屏干扰 |
| **NEWTV2**（5.8.7 玩偶哥哥版） | 什么都搜，片子要全 | `tvbox.json` | 83 站全在，电视剧/综艺/动漫/直播都能搜 |

两个壳的底层都是 TVBox 系，**认的是同一种 json 格式**，所以地址可以互换着填，只是内容侧重不同。FongMi 对多仓支持最好：把 `multi.json` 填进配置地址，设置里能直接切 6 条线路。想在 FongMi 里也随时能“切回全部”，就用 `multi.json` 代替 `4k.json`。

### 两个输入框别填反

| 欄位（各家叫法不同） | 吃什么 | 填哪条 |
| --- | --- | --- |
| 配置 / 接口 / 配置接口 | **json**（单仓或多仓） | `tvbox.json`、`4k.json`、`multi.json` 这类 |
| 直播 / 直播源 / 直播订阅 | **txt 或 m3u**（频道列表） | `list.txt`、`radio.txt` |

填反了就是一片空白。**直播欄可以留空**：`tvbox.json` 里已内嵌 16 个直播源，壳子加载完配置「直播」里就有台。单独填只在你不想让那 16 条混在一起、或想换一套台时才有意义。

---

## 🔥 4K 专线：15 站，玩偶哥哥排第一

`4k.json` 是给 FongMi 用的电影线，顺序是刻意排的，**不是按速度排的**：

| # | 站 | 类型 | 为什么在这个位置 |
| --- | --- | --- | --- |
| 1 | 👽玩偶哥哥┃4K弹幕 | 4K 网盘 + 弹幕 | 老主力，最信任的源，永远第一个 |
| 2 | 🐟盘她┃三盘 | 夸克/阿里/UC 三盘搜索 | 老站，排最前 |
| 3 | 👻盘它┃三盘 | 三盘搜索 | 老站 |
| 4 | 😻夸搜┃夸父 | 夸克盘搜索 | 老站 |
| 5 | 🦋米搜┃夸父 | 夸克盘搜索 | 老站 |
| 6 | 泡泡 \| 4K | 4K 原盘站（含网盘栏目） | 真 20G+ 原盘，实测最快 0.9s |
| 7 | 闪电 \| 4K | 网盘分享检索 | 只留 sd.sduc.live（另两个镜像已被剔） |
| 8 | 蜡笔 \| 4K | 网盘分享检索 | 只留 tvpanpan.site 两个 |
| 9 | 颂歌 \| 4K | 网盘分享检索 | 留 3 个镜像（nxog.fun 太慢剔了） |
| 10 | 花卷 \| 4K | 网盘分享检索 | 两个镜像都快，都留 |
| 11 | 荐片 \| 磁力 | 4K Remux 种子检索 | 单片 20G+ 原盘主要来源之一 |
| 12 | 疾雷吧 \| 磁力 | 4K Remux 种子检索 | 同上 |
| 13 | 🌈优汐┃搜搜 | 四网盘搜索 | 补充，2026-12-25 追加 |
| 14 | 🍄抠抠┃搜搜 | 四网盘搜索 | 补充 |
| 15 | 🐌盘她┃夸父 | 夸克盘搜索 | 补充（来自饭太硬配置，跨内核兼容） |

**前 5 个是老站，永远不动、永远在前。** 后面 10 个是补充：想来更多片源只能往后加，绝不插到老站前面。这条规矩写在 `.github/build_4k_preferred.py` 里，每次构建都执行。

### 三条判据，缺一就删

1. **能连通** — 至少一个镜像返回 200/301/302；全连不上、或全 403 取不到内容的，算死站。
2. **够快** — 各镜像里最快一次首页首包（TTFB）≤ 1 秒。2026-12-25 逐条实测后剔掉 6 条慢/死镜像：`omo2.cc`（总耗时 4.15s）、`go.sduc.store`（首包快但总 12s）、`shandian.blog`（503）、`fmcf.fun`（连不上）、`mmpanpan.site`（503）、`woog.nxog.fun`（总 3.43s）。
3. **是真 4K** — 只认网盘分享、4K 原盘下载站、磁力检索这几类，它们才会出现单片 20G+ 的原盘/Remux。在线 CMS、App 采集、标「免扫4K」的那批，4K 多是 1080p 拉升或低码率重编码，一律当假 4K 删掉。

> 逐站实测数据（含删掉的站和原因）在 [`.github/4k_audit.json`](.github/4k_audit.json)。想加回某个站，改 `.github/4k_sources.json` 的 `pick` 数组。

**为什么没有网盘直连站**（阿里/夸父/UC/千度/疾雷）：你自己网盘里没存电影，这 5 个站只会给空目录，所以不进 4K 专线；主仓 `tvbox.json` 里照旧保留，想看自己网盘的东西切回主仓。

### 饭太硬的配置里能拿的只拿了 1 个

饭太硬那份 50 站里，能跨内核直接用的只有「🐌盘她┃夸父」。他家的「🎈盘搜┃四盘 / 🦋易搜┃四盘」用 `csp_S_zpsGuard`、「💡聚剧┃四盘」用 `csp_SeedhubGuard`，我们的 `fan.txt` 内核里没有这些类，硬加就是 ClassNotFound 的死站，所以不加；另外 🎈盘搜 的域名 `107.173.211.148` 实测 503，也已失效。

### 4K 层不会“今天有明天没”

1. **缺一个补一个** — 构建完按 `pick` 名单逐个核对，缺哪个就从 `.github/4k_snapshot.json` 补回来。
2. **数量不够就不发布** — 4K 专线少于 12 站、主仓少于 60 站，脚本直接退出码 1，线上文件保持上一版，等于自动回滚。
3. **救不了的情况** — 站方自己关站。快照补回来的是“站点定义”，不是内容。

---

## 🔍 聚合搜索：42 个站参与，其余退搜但还能看

搜一部片的结果多少，取决于**几个站参与聚合搜索**。饭太硬那份公开配置 49 站里只有 32 个参与搜索；我们原来 77 个全开，搜一部片被十几个源刷屏。现在按他的体量收到 **42 个**：

- **退搜的是附属站**：直播、球迷、听书、评书、相声、广播、少儿、急救、预告片、MV、动漫、AList、官源 `[js]` 站。
- **站一个都没删**，只是不参与聚合搜索：照常点得进、照常能看。
- **影视主源一个没动**：玩偶哥哥、盘她/盘它、夸搜/米搜、泡泡/闪电/蜡笔/颂歌/花卷、4K 网盘直连 5 个，全部还在搜。

### 为什么搜索里 4K 排不到最前面

2026-12-25 用 ADB 在电视上实测了 NEWTV2 和 FongMi：配置里 4K 站在站点列表最前面，但搜索页第一屏都是「热播｜多线」「厂长｜不卡」这类采集站，还夹着「荐片｜磁力」。

原因是**搜索结果的先后由壳子决定，配置里没有这个参数**：聚合搜索是各站并发去搜，谁先回来、谁给的结果多，谁就排在前面。4K 网盘站要过网盘接口解析，天然慢、单片结果少；采集站和磁力站一条 SQL 就回，还能把同一部片列十几条，所以永远抢在前面。`sites` 数组的顺序只决定点播页的站点排列，不影响搜索结果排序。

配置这边能做的只有两件事：

1. **让某些站不参与搜索**（`searchable` 是全开/全关，没有权重）——已按上面收到 42 个。
2. **换一条更窄的线路**——想看“搜出来全是 4K”，就切 `4k.json`，这一路 15 个站全是网盘原盘和磁力，采集站根本不在这条线里。

另外：搜索页左栏点站名可以只看那一站的结果，比翻一屏屏快。

---

## 🧩 多仓：一条地址，六路切换

`multi.json` 填进配置地址后，壳子「设置 → 配置 / 线路」里会出现 6 条，点一下就切：

- 🏠 全部 83 站（主仓）
- 🔥 4K 电影专线 15 站（玩偶哥哥置顶 + 原盘 + Remux）
- ⚡ 轻量线 11 站（4K + 快线）
- 🎬 电影专线 54 站（4K + 电影采集）
- 🔁 全部站（备用线 gh-proxy.com）
- 🔥 4K 专线（备用线）

线路名里的站数每次构建按实际文件重写，不会出现过时的数字。

**没有删站。** `tvbox.json` 仍然是 83 站一个不少，分片只是同一批站点定义换了个入口：`ext` / `jar` / `spider` 原样带走。少了哪个站，主仓里一定还在。

---

## 💻 网页端：LibreTV

| 用途 | 地址 |
| --- | --- |
| 主地址 | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| 备用① | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| 备用② | `https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |

> LibreTV **不要用 gh-proxy 类加速**：实测会被截断（7778B，只有完整文件的 99%），LibreTV 内置超时又只有 8 秒，拉不全就是白名单解析失败。登录密码不写在公开页面，私下保存。

---

## 为什么必须是两个文件

| | LibreTV | TVBox / FongMi / NewTV2 |
| --- | --- | --- |
| 认的格式 | 首果 CMS 采集接口 | sites / lives / spider |
| 能跑 spider 站吗 | **不能**，没有 Java 解析引擎 | 能 |
| 实际能用的站 | 只有采集站，画质天花板 720P | 全部，含 4K 原盘/网盘 |

LibreTV 是浏览器里跑的（hls.js 软解），TVBox 是安卓原生播放器（硬解，支持 H.265）。所以电视端那份才能出 4K。

---

## 电视上首次加载要十几秒，正常吗

不正常，而且已经修了。关键要分清「配置文件」和「配置文件里让播放器去拉的东西」：

| 东西 | 大小 | 什么时候拉 |
| --- | --- | --- |
| 配置文件 `tvbox.json` | 36KB | 每次重载配置 |
| 全局 spider（`fan.txt`） | 1.41MB | 首次加载、或换了内核 |
| 4K 站点级 jar（`spider.jar`） | 1.77MB | 首次进 4K 站 |

配置文件自己 0.8 秒就下来了，慢的是后两个 1MB 级的大文件。**这两个原来走 ghproxy.net，实测只有 85–91KB/s**：1.41MB 要 15.4 秒、1.77MB 要 20 秒，加起来近 40 秒；而壳子的网络超时又常在 15 秒左右，所以表现就是“转半天，有时直接失败”。

现在大二进制全部走 **gh-proxy.com**（实测 688–831KB/s，快 8–9 倍，md5 逐次校对一致），首次加载从“近 40 秒、还可能超时”降到 **4 秒左右**。电视上还觉得慢，看这三件事：

1. 配置地址用**主地址**（gh-proxy.com），不要用 jsDelivr 那两条（有缓存，还会给旧版）。
2. 盒子把 jar 缓存在本地，第二次进同一个站会快很多；每次都要等，是盒子存储/内存紧，不是源的事。
3. 4K 网盘站要走网盘直链，播 20G+ 原盘卡是带宽问题，和“加载配置慢”是两件事。

---

## 自动维护（每天北京时间 03:00，也支持手动触发）

`.github/workflows/daily.yml` 跑这几步，跑完自动提交：

1. **跟上游** — `build_tvbox.py` 从 `qist/tvbox` 重拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 直接返回 400）；再按 `.github/4k_sources.json` 把 4K 层插到首页最前。
2. **改指自己的仓库** — `rewrite_runtime.py` 把播放器运行时要拉的 `jar` / `fan.txt` / 远程 `js` / 直播列表全部从 `qist/tvbox` 改成自己的 fork `akiivi/tvbox`。上游删库不影响已经发出去的订阅。
3. **拆多仓和分片** — `build_variants.py` 只读 `tvbox.json`，产出 `multi.json`（6 条线路）、`4k.json`（原盘 + 磁力）、`movie.json`（54 站）、`lite.json`（11 站）。
4. **4K 专线编排** — `build_4k_preferred.py` 把 5 个老站置顶插进 `4k.json`，再往末尾追加补充站（含从饭太硬配置里取的 `🐌盘她┃夸父`）。
5. **形态整形** — `patch_shape.py` 给主仓补齐官方 9 个顶层字段、去掉站点级 jar、钉 `fan.txt` 指纹、让附属站退出聚合搜索、生成 `newtv.json`、把多仓线路名对齐真实站数。
6. **4K 镜像优选** — `tune_4k_domains.py` 按实测白名单过滤每个 4K 站的镜像，剔死域名和慢镜像（过滤后为空就不动，宁可慢也不删空）。
7. **剔死源（只针对 LibreTV 那份）** — `check_sources.py` 每条试 2 轮，**连续 3 天不通才剔除**；剔除的进观察名单，每天继续探，一恢复自动加回。
8. **补新源** — `discover_sources.py` 从 5 个公开源清单收集候选，按「域名 + 路径」去重，测活通过的才收，总量封顶 90。
9. **生成状态页** — `build_status.py` 把数字写进 `status.json`、`badge.json` 和上面的状态表。

**范围要说清**：第 7 步查的是 `libretv-sources.json` 里的采集源和直播源；TVBox 那 83 个站是 jar 解析类，没有能用 HTTP 状态判活的接口，所以**不做每日测活**——4K 那 15 个是逐条实测过的，之后靠快照兜底，不逐站探。

---

## ⚠️ 使用注意

1. **两个地址不能混用**：LibreTV 读不了 `tvbox.json`，TVBox 也读不了 `libretv-sources.json`。
2. **4K 网盘站要先授权**：想在泡泡/闪电/蜡笔/颂歌/花卷里看到正片而不只是海报，需要先在壳子里对网盘做一次扫码授权。
3. **盒子的解码器要吃得下 H.265 + 高码率**；20G+ 原盘走网盘直链，家里带宽不够会卡，这是带宽问题，不是源的问题。
4. 想加站：改 `libretv-sources.json` 的 `sources` 数组，或者开个 Issue 把地址发来。

---

## 关于「依赖别人的仓库」

分两层看，很多人在这里搞混：

- **你实际在看的站**：订阅文件里每条地址都直连站方域名（比如 `api.ffzyapi.com`），**不经过任何人的仓库**。别人的仓库停更，不影响你已经在看的站。
- **发现新站**：这一步需要线索，用的是几个公开清单仓库。它们停更是「发现不到新站」，不是「看不了」。

采集站没有官方目录、也不发公告，所以「完全脱离索引、只连站方」这件事在发现环节做不到。能做的就是把线索渠道分散到多个仓库，一个停更不影响其它，并且随时可以手工加一条。
