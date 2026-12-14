# 自用播放源

两个文件，两种格式，别混用。

| 文件 | 给谁用 | 订阅地址 |
| --- | --- | --- |
| `libretv-sources.json` | LibreTV（浏览器/网页版） | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/libretv-sources.json` |
| `tvbox.json` | TVBox / FongMi（安卓电视端） | `https://fastly.jsdelivr.net/gh/akiivi/libretv-sources@main/tvbox.json` |

没走 `cdn.jsdelivr.net` 是因为它在部分网络下 TLS 握手被阻断，`fastly` 镜像稳定。备用镜像：`gcore.jsdelivr.net`、`testingcf.jsdelivr.net`。

## 两个文件为什么不能共用

LibreTV 只认首果 CMS 的采集接口，TVBox 配置里七成是需要 Java 解析引擎的 `spider` 站，LibreTV 跑不了那些。反过来 TVBox 也不读 LibreTV 的 JSON 结构。所以各用一份。

## 自动维护

`.github/workflows/daily.yml` 每天北京时间 03:00 跑一次：

- `build_tvbox.py`：从上游 `qist/tvbox` 重新拉配置，把 `./js/xxx.js`、`./jar/fan.txt` 这类相对路径改写成结对地址，中文文件名做百分号编码（不编码 gh-proxy 会返回 400），生成新的 `tvbox.json`。
- `check_sources.py`：逐个测 `libretv-sources.json` 里的源，失败记一次，**连续 3 天失败才剔除**；被剔除的进观察名单每天继续探，恢复了自动加回来。计数存在 `.github/health.json`。

改源直接编辑两个 JSON 即可，脚本不会覆盖你手加的条目（只会剔除测不通的）。
