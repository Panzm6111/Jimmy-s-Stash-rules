# 社区规则如何接入

[接入计划](../research/subscription-plan.json)记录分类与转换范围，[来源锁定文件](../research/sources.lock.json)和[社区清单](../research/community-sources.json)记录来源。版本、许可和署名以[来源说明](SOURCES.md)和[许可目录](../licenses/)为准。

## 主要来源

| 来源 | 主要用途 |
|---|---|
| [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script) | 常见应用、媒体、系统服务、国内分流和 Stash 基础广告 |
| [MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat) | 国内服务完整版、东方财富、网络校时、社交与 AI、Clash 基础广告 |
| [SukkaW](https://github.com/SukkaW/Surge) | AI 域名补充，和其他来源合并、去重 |
| [AWAvenue](https://github.com/TG-Twilight/AWAvenue-Ads-Rule) | Stash 手机广告补充，位于 GEOIP CN 之后、最终兜底之前 |

## 更新与复核

兼容的分类由设备直接订阅。需要格式转换、合并或去重的 7 份来源由[云端维护](MAINTENANCE.md)处理。检查上游时同时看分类范围、许可、规则类型和异常增减。客户端直订的内容可能早于仓库快照变更。

国内服务使用完整分类，保留关键域名和 GEOIP CN 兜底。TikTok 功能请求和广告分类分开判断。发现疑似错分流，先核对该设备下载的规则条数，再看发生问题时的命中顺序与真实出口。

[订阅与资源更新](UPDATES.md) · [实际分流](ROUTING.md) · [广告处理](ADBLOCKING.md)
