# 影视订阅地址（LibreTV、TVBox）· 自动更新

两个主订阅文件，一个给电视 TVBox，一个给 LibreTV 网页端；另有三个可选分片（多仓 / 4K 专线 / 电影专线）。**地址直接复制，不用改。**

---

## 📊 现在什么状态

![订阅状态](https://img.shields.io/endpoint?url=https%3A%2F%2Fraw.githubusercontent.com%2Fakiivi%2Flibretv-sources%2Fmain%2Fbadge.json)

<!-- STATUS_START -->
> 🕒 **最近一次构建**：2026-12-25 09:56（北京时间） · 状态：✅ 正常

| 项目 | 数量 | 说明 |
| --- | --- | --- |
| 主仓站点 | **83** | 门槛 ≥ 60 |
| 其中 4K 站 | **13** | 门槛 ≥ 11，只算真 4K 网盘/磁力 |
| 参与搜索 | **81** | 除 2 个纯入口站外全开 |
| 站点级 jar | **13** | 指自己的 fork `akiivi/tvbox` |
| 直播源 | **16** | 跟 tvbox.json 同步刷新 |
| 4K 专线 | **13** | `4k.json` |
| 电影专线 | **54** | `movie.json`（4K + 电影采集） |
| LibreTV 源 | **74** | `libretv-sources.json` |
| 观察名单 | **4** | 连续 3 天不通、已移出，恢复自动加回 |

机器可读：`status.json` · 徽章：`badge.json`（shields.io endpoint）
<!-- STATUS_END -->

上面这张表每次构建自动重写（`.github/build_status.py`），数字取自构建产物本身，不是手填的。同一份数据还有机器可读版 `status.json`，徽章读的是 `badge.json`。它说明的是「这次构建出来的订阅完不完整」，**不是**「某个站方此刻快不快」——站方速度天天变，放进状态页只会变成假指标。

---

## 📺 电视端：TVBox / FongMi / 影视仓

| 用途 | 订阅地址 | 实测（2026-12-25） |
| --- | --- | --- |
| **主地址** | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 0.87s / 20.1KB |
| 备用① | `https://ghproxy.net/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 1.16s，小文件没问题 |
| 备用② | `https://gh-proxy.org/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` | 200 / 0.67s，**有缓存**：实测提交 10 分钟后仍给旧版 |
| 备用③ | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | 200 / 0.38s，CDN 可能延迟几小时 |
| 备用④ | `https://gcore.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` | 200 / 3.07s，同上会延迟 |

83 个站点 + 16 个直播源 = 原有采集/spider 站 70 个 + **13 个真 4K 层**（网盘原盘、网盘直连、磁力，能出单片 20G+ 那一类）。**81 个站参与全局搜索**（只有「【神秘的哥哥们】」和「配置中心」这两个纯入口站不进搜索），见下面「搜索」。

> ⚠️ 所有加速线路都有边缘缓存，只是长短不同：改完立刻看，可能拿到的还是上一版。箱子里看着没变，就换表里另一条地址重载，或过几分钟再试。想强制刷 jsDelivr 那条，打开 `https://purge.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json`。

### 电视上首次加载要十几秒，正常吗

不正常，而且已经修了。关键是要分清「配置文件」和「配置文件里让播放器去拉的东西」：

| 东西 | 大小 | 什么时候拉 |
| --- | --- | --- |
| 配置文件 `tvbox.json` | 20KB | 每次重载配置 |
| 全局 spider（`fan.txt`） | 1.41MB | 首次加载、或换了内核 |
| 4K 站点级 jar（`spider.jar`） | 1.77MB | 首次进 4K 站 |

配置文件自己 0.9 秒就下来了，慢的是后两个 1MB 级的大文件。**原来这两个走 ghproxy.net，实测只有 85–91KB/s**：1.41MB 要 15.4 秒、1.77MB 要 20 秒，加起来近 40 秒；而壳子的网络超时又常在 15 秒左右，所以表现就是“转半天，有时直接失败”。

2026-12-25 已把大二进制全部改走 **gh-proxy.com**（实测同一个 jar 是 688–831KB/s，快 8–9 倍，md5 逐次校对一致），首次加载从“近 40 秒、还可能超时”降到 **4 秒左右**。电视上还觉得慢，看这三件事：

1. 配置地址用表里的**主地址**（gh-proxy.com），不要用 jsDelivr 那两条。
2. 盒子把 jar 缓存在本地，第二次进同一个站会快很多；如果每次都要等，是盒子存储/内存紧，不是源的事。
3. 4K 网盘站本身要走网盘直链，播 20G+ 原盘卡是带宽问题，和“加载配置慢”是两件事。

---

## 🔥 4K 层：只留真 4K 网盘（13 个站）

2026-12-24 在家庭宽带全量实测了上一版塞进去的 39 个 4K 站，砍到 13 个。三条判据，缺一就删：

**位置**：这 13 个整块排在站点列表最前面（第一屏就是 4K 网盘），块内顺序 = 授权入口 → 网盘分享/原盘 → 网盘直连 → 磁力，磁力压最后。想改顺序就调 `.github/4k_sources.json` 的 `pick` 数组顺序，`pick` 的顺序就是首页顺序。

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

### 4K 层不会“今天有、明天没”

4K 站是从上游清单 `niubihu1/tvbox` 的 `1.json` 里按名字挑的。上游挂了、改名字、删条目，都可能让某一天构建出不来 4K 站。所以发布前多了一道闸（`.github/rewrite_runtime.py`）：

1. **缺一个补一个。** 构建完按 `pick` 名单逐个核对，缺哪个就从 `.github/4k_snapshot.json`（上一份好用的定义）补回来。不是“整层清零才补”，少一个也补。已实测：删 3 个、删光 13 个，都能原样补回。
2. **数量不够就不发布。** 总站数 < 60、或 4K 站 < 11，脚本直接退出码 1，后面的“提交变更”步骤根本不跑 —— 线上文件还是上一版，等于自动回滚。
3. **pick 是唯一权威。** 想让某个 4K 站下架，从 `pick` 删掉它即可，快照不会把它复活。阈值和位置都在 `.github/publish.json`。

**救不了的情况**：站方自己关站。4K 站的地址是站方本体（`pomo.mom`、`sduc.live` 这类），站方域名一停，任何仓库都救不了 —— 快照补回来的是“站点定义”，不是内容。这种只能等上游换镜像，或者你手工换一条。

---

## 🧩 多仓：一条地址，五路切换

上面那张表是**单仓**（一个文件 = 全部 83 站）。想在壳子里直接切「只看 4K」「只看电影」，用多仓：

| 用途 | 地址 |
| --- | --- |
| **多仓（推荐）** | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/multi.json` |
| 多仓备用 | `https://ghproxy.net/https://raw.githubusercontent.com/akiivi/libretv-sources/main/multi.json` |

填进去后，壳子的「设置 → 配置 / 线路」里会出现 5 条，点一下就切：

- 🏠 **全部 83 站（主仓）** — 就是原来的 `tvbox.json`，什么都不少
- 🔥 **4K 专线 13 站** — 只有那 13 个真 4K 网盘/磁力站，第一屏全是单片 20G+ 那一类
- 🎬 **电影专线 54 站** — 13 个 4K 站 + 41 个电影向采集站；动漫 / 少儿 / 听书 / 广播 / 直播 / 教学 / MV 不放进这一路
- 🔁 全部（备用线 `ghproxy.net`）、🔥 4K（备用线）

分片也可以单独填（不想要多仓界面时）：

| 分片 | 地址 |
| --- | --- |
| 只要 4K | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/4k.json` |
| 只要电影向 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/movie.json` |
| 备用线把域名换成 `https://ghproxy.net/` | 路径不变 |

**没有删站。** `tvbox.json` 仍然是 83 站一个没少，分片只是同一批站点定义换了个入口：站点整块复制、`ext`/`jar`/`spider` 原样带走，跟主仓同源同版。少了哪个站，主仓里一定还在。

**代价说清楚**：分片是“更窄”，不是“更全”。4K 专线的搜索范围就只有那 13 个站，想搜全站切回主仓；电影专线砍掉的 29 个是动漫/少儿/听书/广播/直播/教学类，要听书看球也是切主仓。4K 专线第一位保留了「🐯牛虎 ┃ 配置中心」，因为网盘直连那 5 个站要先在那儿扫码授权一次才有正片。

---

## 🎬 影视地址 / 📺 直播地址：两个欄位不是一回事

TVBox 系壳子（TVBox 原版、FongMi、影视仓、NewTV2 这些二改）设置里通常是**两个输入框**，喂的东西完全不同，填反了就是一片空白：

| 欄位（各家叫法不一） | 吃什么 | 填我们的哪条 | 注意 |
| --- | --- | --- | --- |
| 配置地址 / 接口 / 配置接口 | **json**（单仓或多仓） | 主仓 `tvbox.json`；想 App 内切线路就 `multi.json` | 只认 json，填 txt/m3u 会解析失败 |
| 直播 / 直播源 / 直播订阅 | **txt 或 m3u**（频道列表） | 自建 `list.txt`（见下表） | txt 是 `频道名,地址` + `#genre#` 分组；VLC 这类纯播放器不认 txt，只能 m3u |

**关键一点：直播欄可以留空。** 我们的 `tvbox.json` 里已经内嵌了 16 个直播源（`lives` 字段），壳子加载完配置，「直播」里就有台，不用再单独填。单独填只在这两种情况下有意义：想换一套更顺手的台，或者只留一条线路、不想让那 16 条混在一起。

要单填，用自己 fork 里的这两条（地址在自己仓库里，站方挂了还能改，是唯一“可控”的直播地址）：

| 用途 | 地址 | 实测（2026-12-25） |
| --- | --- | --- |
| 电视直播（TVBox txt，3 个分组） | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/tvbox/master/list.txt` | 200 / 0.90s / 16KB |
| 电台广播（6 个分组） | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/tvbox/master/radio.txt` | 200 / 1.22s / 106KB |

> 那 16 条里的外部直播源（范明明 ipv6、YanG、肥猫…）在构建机上实测是 503，那是**屏蔽海外 IP**，国内家宽通常正常——不要当“死站”判据。自建那两条是自己托管，两边都能拉。

**两个壳子的差别**：

- **FongMi（影视 / OK 影视）** 对**多仓**支持最好，`multi.json` 填进配置地址后，在「配置」里能直接切 5 条线路；单仓（`tvbox.json`）也完全能读。
- **NewTV2** 这类二改壳子有些只认**单仓**，那就填 `tvbox.json`；想只看 4K 就填 `4k.json`。判断方法很简单：填多仓后列表里能看到“线路/仓库”列表就是支持，看不到就回单仓。

两者都不需要为 4K 单独装什么：4K 是配置里的站点，不是单独的接口。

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
2. **jsDelivr 的 `@main` 有缓存**，最长可能压 12 小时；想要“改完立刻生效”用 gh-proxy.com 那条。
3. 想强制刷新 CDN 缓存，浏览器打开：`https://purge.jsdelivr.net/gh/akiivi/libretv-sources@main/文件名`

### 搜索：全开，一个站都不藏

影视壳子（FongMi / 影视仓 / NewTV）找片主要靠全局搜索：站不进搜索，除了手动点进站里翻分类就没入口，等于废掉半个站。所以这里反过来做——**把每个内容站的 `searchable` / `quickSearch` 全部置 1**，只有「【神秘的哥哥们】」和「🐯牛虎 ┃ 配置中心」这两个纯入口站不参与搜索（它们本身没片子，搜出来只占位，列表里照样看得到）。

有一条容易被忽略：上游默认把 **5 个 4K 网盘直连站（阿里 / 夸父 / UC / 千度 / 疾雷）设成不搜索**。也就是说照抄上游的话，4K 网盘在搜索里根本不出现，只能手动点进去。这里按 `publish.json` 的 `searchable_all: true` 把它们打开了，搜索里能直接搜到自己网盘里的 4K 原盘（要先在配置中心授权一次）。

**搜索结果多怎么办？** 那是 83 个站聚合搜索的必然结果，同一部片子被十几个源列一遍，是这类订阅的常态，不能在配置层面只让某类站少出结果（`searchable` 是全开或全关的开关，不是权重）。想在壳子里少看几条，用播放器自己的开关：搜索页只搜当前站点，或者按需关掉聚合搜索。配置这边选择宁全不缺。

另外说明：我扫过一遍，83 个站里**没有真正重复的站**（同一个解析类配不同后端的，属于不同内容源），所以没有靠删站来“瘦身”，删了只会少片源。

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

`.github/workflows/daily.yml` 跑六步，跑完自动提交：

1. **跟上游** — `build_tvbox.py` 从 `qist/tvbox` 重新拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 直接返回 400）；再按 `.github/4k_sources.json` 把 4K 层插到首页最前。
2. **改指自己的仓库 + 兜底** — `rewrite_runtime.py` 把播放器运行时要拉的 `jar` / `fan.txt` / 远程 `js` / 直播列表全部从 `qist/tvbox` 改成自己的 fork `akiivi/tvbox`。**大二进制（1.41MB fan.txt、1.77MB spider.jar）2026-12-25 起统一走 gh-proxy.com**（实测 688–831KB/s；ghproxy.net 只有 85–91KB/s，1MB 级的包要 15–20 秒，电视端直接超时），小文本也走同一条。改完再从快照补齐 4K 层、把 4K 整块顶到最前、按 `publish.json` 做数量守门和搜索全开。上游删库不影响已经发出去的订阅。
3. **拆多仓和分片** — `build_variants.py` 只读 `tvbox.json`，产出 `multi.json`（5 条线路）、`4k.json`（13 站）、`movie.json`（54 站）。4K 站少于 `min_4k`、或电影分片少于 30 站，这一次就不写文件，线上保持上一版——分片不会出现“今天有明天空”。
4. **剔死源（只针对 LibreTV 那份）** — `check_sources.py` 每条试 2 轮，**连续 3 天不通才剔除**；剔除的进观察名单，每天继续探，一恢复自动加回（实测逻辑在 `.github/check_sources.py` 第 104–121 行）。**范围要说清**：查的是 `libretv-sources.json` 里的采集源和直播源；TVBox 那 83 个站是 jar 解析类，没有能用 HTTP 状态判活的接口，所以**不做每日测活**——4K 那 13 个是 2026-12-24 一次性实测，之后靠快照兜底，不逐站探。
5. **补新源** — `discover_sources.py` 从 5 个公开源清单收集候选，按「域名 + 路径」去重（忽略 http/https、`api.php`、`/at/json` 这些差异），测活通过的才收，总量封顶 90。
6. **生成状态页** — `build_status.py` 把上面这些数字写进 `status.json`、`badge.json` 和 README 的状态表。它不联网，只管“这份订阅完不完整”。

只做第 2 步会越剔越空，所以第 5 步是必须的。

---

## 关于「依赖别人的仓库」

分两层看，很多人在这里搞混：

- **你实际在看的站**：订阅文件里每条地址都直连站方域名（比如 `api.ffzyapi.com`），**不经过任何人的仓库**。别人的仓库停更，不影响你已经在看的站。
- **发现新站**：这一步需要线索，用的是几个公开清单仓库。它们停更是「发现不到新站」，不是「看不了」。

采集站没有官方目录、也不发公告，所以「完全脱离索引、只连站方」这件事在发现环节做不到。能做的就是把线索渠道分散到多个仓库，一个停更不影响其它，并且随时可以手工加一条。

想加站直接改 `libretv-sources.json` 的 `sources` 数组，或者开个 Issue 把地址发我。
