# Jimmy 的 Stash 与 Clash 规则

只发布当前这两份配置，沿用原订阅地址：

| 客户端 | 最新主订阅 |
|---|---|
| Stash | [config/stash.yaml](config/stash.yaml) |
| Clash Verge | [config/clash-verge-auto.yaml](config/clash-verge-auto.yaml) |

Stash 与 Clash 当前版本均为 ROUTE-20261216.2。`AI组` 默认选 `AI Top12`，美国线路优先。美国线路全部不可用时先试欧洲，再试亚洲。美国线路恢复后优先切回。AI 地区组内健康线路按 200 毫秒容差切换。

TikTok 默认选 AI组，另有自动节点、日本、台湾、香港、新加坡、欧洲可手选。手动节点只列机场线路，总代理保留通用模式和所有单节点。

应急可手动选 `自动节点`，可用全机场，含香港。用完请手动切回 `AI Top12`。总代理、YouTube 和 Telegram 默认最优速组，Netflix 默认美国。[节点与规则顺序](docs/ROUTING.md)

ChatGPT、Gemini、Claude、国产 AI、Apple 智能和已确认的登录依赖共用该组。Google 搜索、GitHub 和 X 的共享主站也走 AI组。[覆盖范围与设备核对](docs/AI-COVERAGE.md)

## 使用

Stash 导入原公共URL，并关联设备上的私人订阅覆写：

```text
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash.yaml
```

保留私人机场与证书，刷新“机场”后选择出口。Stash继续保留HTTP改写与广告脚本；具体步骤见[Stash导入](docs/SUBSCRIBE.md)。曾出现配置自动更新后暂时无节点的反馈，根因尚未确定，见[节点排查](docs/SUBSCRIPTION.md#更新后只有分组没有节点)。

Clash Verge 导入完整远程配置，开启1440分钟自动更新：

```text
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-auto.yaml
```

私人机场和启动后备仅留在设备的私人Merge；全局Merge不再粘贴Jimmy规则快照。规则、策略组和顺序随主订阅更新，机场节点也独立更新。Clash 使用基础广告集和共享的精确广告域名表，见[Clash使用说明](docs/CLASH-VERGE.md)。

## 自动更新

Stash 直订 29 份上游规则，Clash 直订 28 份。客户端每 24 小时尝试刷新。另有 7 份来源由 GitHub 每天北京时间 12:17 计划转换，有变化并通过检查后发布。策略组、内联后备和规则顺序随主配置更新。[更新说明](docs/UPDATES.md)

## 需求、沟通和维护源

- 统一主文档：[PROGRESS.md](PROGRESS.md)。Stash / Clash规则维护、调试结论、进度与历史共用这一份；确认需求、关键取舍、沟通和历史证据原文继续保留。
- 需求与实现规格：[AD-ARCHITECTURE](docs/AD-ARCHITECTURE.md)、[App范围](docs/APP-INVENTORY.md)、[分流](docs/ROUTING.md)、[AI覆盖](docs/AI-COVERAGE.md)。
- 来源、许可和验证证据：[SOURCES](docs/SOURCES.md)、[COMMUNITY-SOURCES](docs/COMMUNITY-SOURCES.md)、[research](research/)、[licenses](licenses/)。
- `templates/stash-main.yaml`、`templates/stash-core.stoverride`和`modules/`是生成最新版的维护源，不是另一套安装版本。`rules/`、`scripts/`是最新配置的依赖；`tools/`、`tests/`负责生成、转换和验证，不能只保留两个YAML而删除这些依赖。
- 旧Clash独立配置、全局Merge、扩展脚本及Windows定时发布工具已退役，不再生成或提供旧入口。本次按用户明确要求重建Git历史；原公开历史只在本机忽略目录保留恢复备份。

实际iPhone广告效果、服务地区限制和机场可用性需设备验证，规则数量或CI通过不代表这些已验收。私人URL、节点凭据和证书不进入公开仓库。自动签到继续暂停。
