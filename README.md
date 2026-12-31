# 🐄 奶牛影视 · 每天自动重建的影视订阅

> 名字来自我家那只从路边捡回来的猫。内容是我自己在电视上天天用的配置，公开出来，谁想用谁拿。
> 仓库 `akiivi/libretv-sources`，主线地址永远是 `tvbox.json`，别记其它。
> 觉得有用点右上角的 **★ Star** 就行，不用打招呼——这是判断还要不要继续维护的唯一信号。

## 先看这个：它跟大多数公开配置仓不一样在哪

大部分公开配置是“几百个站堆在一起，没人知道明天还活不活”。这个仓反过来做：

1. **每天凌晨 03:00 自动重建一次**，不是一份再也不动的死文件。建完跑四道守门：站数低于 60、4K 站低于 11、内核 md5 对不上、解析器缺失——任何一条不过就不覆盖，宁可保留昨天能用的那份。
2. **4K 是单独一条线**（`4k.json`，17 个站），全部是网盘原盘和磁力 Remux。主仓 83 个站一个不删，但 4K 不跟采集站混在一起——在 FongMi 里搜片，不会先弹出一屏 720p。
3. **主仓不挂站点级 jar**。很多仓为了加站，给单个站挂 jar，结果老壳子（NewTV2 这类）加载到一半就白屏。这里只有一个顶层 spider，指向自己的 fork，老壳子能吃。
4. **镜像每天现场测速**。4K 站每个都有好几个域名，谁快谁慢天天在变。建的时候并发实测每个镜像的首包时间，快的排前、慢的沉后，壳默认用第一个，等于每天自动换最快入口。今天实测：快映 0.33s、泡泡 0.59s、颂歌 0.75s、闪电 6.4s（它只有一个镜像，换不掉）。
5. **坏了会自愈**。连续 3 天不通的站进观察名单移出去，恢复后自动加回。不是删了就没了。
6. **两个壳分工明确，不用来回换源**：看电影用 FongMi 填 `4k.json`，看剧/综艺/动漫用 NewTV2 填 `tvbox.json`。
7. **站数不吓人，但每个都摸过**。83 个站里 42 个参与搜索，剩下的是附属站（直播/听书/少儿/动漫），点得开、不抢搜索结果。

## 📊 现在什么状态

<!-- STATUS_START -->
> 🕒 **最近一次构建**：2026-12-31 08:15（北京时间） · 状态：✅ 正常

| 项目 | 数量 | 说明 |
| --- | --- | --- |
| 主仓站点 | **83** | 门槛 ≥ 60 |
| 其中 4K 站 | **17** | 门槛 ≥ 11，只算真 4K 网盘/磁力 |
| 参与搜索 | **42** | 附属站（直播/听书/少儿/动漫）退搜，站还在、点得开 |
| 站点级 jar | **0** | 指自己的 fork `akiivi/tvbox` |
| 直播源 | **4** | 跟 tvbox.json 同步刷新 |
| 4K 专线 | **17** | `4k.json` |
| 电影专线 | **54** | `movie.json`（4K + 电影采集） |
| LibreTV 源 | **26** | `libretv-sources.json` |
| 观察名单 | **5** | 连续 3 天不通、已移出，恢复自动加回 |

机器可读：`status.json` · 徽章：`badge.json`（shields.io endpoint）
<!-- STATUS_END -->

## 🔗 所有地址，一张表

| 给谁 | 填什么 | 地址 |
| --- | --- | --- |
| **TV 主地址**（首选） | 配置 / 接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` |
| TV 备用① | 配置 / 接口 | `https://ghproxy.net/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` |
| TV 备用②（有缓存） | 配置 / 接口 | `https://gh-proxy.org/https://raw.githubusercontent.com/akiivi/libretv-sources/main/tvbox.json` |
| **4K 电影专线** | 配置 / 接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/4k.json` |
| 电影专线 | 配置 / 接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/movie.json` |
| 轻量线（11 站） | 配置 / 接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/lite.json` |
| 多仓（壳内切线路） | 配置 / 接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/multi.json` |
| 同名副本 | 配置 / 接口 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/newtv.json` |
| 电视直播 | 直播 / 直播源 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/tvbox/master/list.txt` |
| 电台广播 | 直播 / 直播源 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/tvbox/master/radio.txt` |
| **LibreTV 网页**（首选） | 订阅源 | `https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| LibreTV 备用① | 订阅源 | `https://quantil.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| LibreTV 备用② | 订阅源 | `https://gh-proxy.com/https://raw.githubusercontent.com/akiivi/libretv-sources/main/libretv-sources.json` |

## 🚀 三步上手

1. 电视装 **FongMi**（看电影）或 **NewTV2**（看剧看综艺），哪个版本都行。
2. 设置 → 配置地址 / 接口 → 粘贴上表里那一条 → 确定 → 等它拉完（首次 10–30 秒，要拉 83 个站）。
3. 直播单独一个框填 `list.txt`，电台填 `radio.txt`。

**两个框别填反**：配置 / 接口吃 json，直播吃 txt / m3u。填反了就是一直转圈或者白屏。

## 📺 LibreTV 怎么配

- **网页里配**：设置 → 源管理 → 数据源订阅 → 粘贴上表「LibreTV 网页」那条 `testingcf` 地址 → 点「订阅」。已经订阅过的，换成这条新地址重新订阅（或点条目上的 **⟳** 强制同步）；点播源和直播源会一起导入。**以前填的 gcore / fastly 地址目前缓存还停在旧版 73 条，先别用。**
- **自建 Docker / Node 部署**：在 `.env` 里加一行，首次访问会自动导入。这里不要配 `HTTP_PROXY`——下面这些点播源都是家庭网络直连实测通过的：

```env
DEFAULT_SUBSCRIPTIONS=["https://testingcf.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json"]
```

当前 LibreTV 点播源 **26 条**（新增 5 条直连好源，并把 360 资源换成更快的 hls 端点），直播源 **7 条**；点播不走代理。

## 📺 两个壳怎么分工

| 壳 | 定位 | 填哪条 | 为什么 |
| --- | --- | --- | --- |
| **FongMi** | 看电影专用 | `4k.json` | 17 站全是网盘原盘 + 磁力 Remux，搜出来就是 20G+ 那一类 |
| **NewTV2** | 什么都搜，片子要全 | `tvbox.json` | 83 站全在，电视剧 / 综艺 / 动漫 / 直播都能搜 |

## 🔥 4K 专线：17 站，玩偶哥哥排第一

顺序不是随手排的：前 5 个是多年惯用的老站（不动），后面按“清晰度优先”——磁力 Remux 和原盘站排在网盘分享检索站前面。

| # | 站 | 类型 | 备注 |
| --- | --- | --- | --- |
| 1 | 👽玩偶哥哥┃4K弹幕 | 4K 网盘 + 弹幕 | 老主力；**最后一层详情页会列出每个文件多少 G** |
| 2 | 🐟盘她┃三盘 | 夸克 / 阿里 / UC 三盘 | 老站 |
| 3 | 👻盘它┃三盘 | 三盘搜索 | 老站 |
| 4 | 😻夸搜┃夸父 | 夸克盘搜索 | 老站 |
| 5 | 🦋米搜┃夸父 | 夸克盘搜索 | 老站 |
| 6 | 泡泡 \| 4K | 4K 原盘站 | 实测 0.59s，镜像每日重排 |
| 7 | 荐片 \| 磁力 | 4K Remux 种子 | 20G+ 原盘主要来源 |
| 8 | 疾雷吧 \| 磁力 | 4K Remux 种子 | 同上 |
| 9 | 🧲新6V┃磁力 | 4K Remux 种子 | 同上 |
| 10 | 闪电 \| 4K | 网盘分享检索 | 只有一个镜像，首包 6.4s，慢但活着 |
| 11 | 蜡笔 \| 4K | 网盘分享检索 | 两镜像实测在线 |
| 12 | 颂歌 \| 4K | 网盘分享检索 | 三镜像，ogkk 0.75s 最快 |
| 13 | 花卷 \| 4K | 网盘分享检索 | 两镜像都快 |
| 14 | 🌈优汐┃搜搜 | 四网盘搜索 | 补充站 |
| 15 | 🍄抠抠┃搜搜 | 四网盘搜索 | 补充站 |
| 16 | 🐌盘她┃夸父 | 夸克盘搜索 | 补充站 |
| 17 | 快映 \| 4K | 网盘分享检索 | 实测 0.33s，全仓最快的一个 |

## 🔍 怎么一眼看出真假 4K

三种办法，从可靠到不可靠排序：

1. **看体积（最准）**。玩偶哥哥的详情页会列出每个文件的实际大小：10G 以上、20–60G 那一段才是真 4K 原盘；3–5G 是 1080p 压的；1–2G 就是手机水平。磁力站（荐片/疾雷吧/新6V）的种子名本身带 `2160p` `Remux`，也是体积逻辑。
2. **播放时看视频信息**。FongMi 播放中按菜单键 → 视频信息：码率 15–20Mbps 以上算真 4K（Remux 会到 40–80Mbps）；只有 3–8Mbps，就是 1080p 套了个 4K 名。
3. **只看标题里写 4K 的，最不可靠**。很多站标题写 4K、实际给 1080p，这是常态不是意外。

为什么不在配置里直接显示体积：字幕/码率/体积这些字段是站方数据决定的，配置层改不了；不同站能拿到的东西不一样，玩偶哥哥能拿到，闪电、颂歌那类只能拿到标题。

## 🧭 为什么只有 83 个站，不是 300 个

一个站要进这张表，要过三关：

1. **解析类在内核里**。配置文件里写个花哨的名字没用，得我们用的那套内核（`fan.txt`）真的有这个类，否则点开就报解析器加载失败。
2. **搜索接口真能出片**。用 suggest 接口实打实地搜一次，出 0 条的不要。注意：主页返回“closed”、返回“域名未授权”，都不等于死站——闪电、蜡笔、颂歌、花卷全是这个表现，但它们搜索能出片。
3. **首包不能拖后腿**。域名实测 TTFB 超过 2.5 秒、总耗时十几秒的，别进来。

三百个站里能过这三关的，大概就是这个数。剩下的不是不能用，是用了会踩坑。

## 🚫 这个仓不做的事

- **不拿在线采集站冒充 4K**。在线站要转码分发，单部真 4K 是 20–60G，它们给的是 1080p 套个 4K 名。4K 线只收网盘原盘和磁力种子——这两类是文件级，体积摆在那儿。
- **不挂别人的 jar**。有些配置里加站靠挂 1MB 的第三方 jar，对方删文件就全废。宁可少几个站。
- **不刷站数**。凑到 300 个站只会让加载变慢、搜索变乱。
- **不把附属站砍掉**。直播 / 听书 / 少儿 / 动漫这些站只是不参与搜索，站还在，点得开。

## ⚙️ 每天自动做什么（9 步）

1. `build_tvbox.py` 拉上游站点，重写内核地址
2. `rewrite_runtime.py` 把运行时依赖改成自己的 fork
3. `build_variants.py` 生成电影线 / 轻量线 / 多仓
4. `build_4k_preferred.py` 拼 4K 专线，玩偶哥哥置顶
5. `patch_shape.py` 补齐壳需要的字段，生成 newtv 副本
6. `tune_4k_domains.py` 实测 4K 镜像，按当天速度重排
7. `check_sources.py` 逐站测活
8. `discover_sources.py` 找新站
9. `build_status.py` 更新状态表和徽章

## ⚠️ 用之前知道几件事

- 首次加载慢 10–30 秒是正常的，在拉 83 个站。
- 我只保证“我这边能看”，不保证你那边能看——各地网络对同一批域名的连通性差很多。
- 仓库里没有任何片源，全是公开接口的地址集合。内容版权归各站方，仅供个人学习测试，请于 24 小时内删除，喜欢请支持正版。
- 上游依赖：站点来自 `qist/tvbox`，内核是自己 fork 的 `akiivi/tvbox`。上游改名或删文件，这边会跟着坏，坏了看 `status.json`。
