# Jimmy 的 Stash 与 Clash 规则

**ROUTE-20261223.4** · [快速开始](docs/QUICKSTART.md) · [项目近况](PROGRESS.md#current) · [更新周期](docs/UPDATES.md#建议更新频率) · [维护流程](docs/MAINTENANCE.md)

## 选择导入方式

| 手上的链接 | 操作 |
|---|---|
| 本人专用订阅或 Stash 导入码 | 按机场和客户端导入一条，已包含节点与分流。无需另加机场覆写或 Merge。链接、二维码和下载文件都要保密。 |
| 下表中的 GitHub 公共配置 | 含规则、DNS 和分组。按机场接入自己的节点，见 [Stash 本地覆写](docs/SUBSCRIBE.md) 或 [Clash 卡片 Merge](docs/CLASH-VERGE.md)。 |
| 已在用的配置 | 刷新原地址即可。试用另一种方式时单独新建，保留原配置以便切回。 |

### GitHub 公共配置

下表保留四个稳定地址。两个机场共享分流、DNS 和广告处理逻辑，各自维护线路名单。

| 版本 | Stash | Clash Verge |
| --- | --- | --- |
| NCloud Rules | [下载 stash.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash.yaml) | [下载 clash-verge-auto.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-auto.yaml) |
| Cat Rules | [下载 stash-cat.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash-cat.yaml) | [下载 clash-verge-cat.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-cat.yaml) |

## 日常选线

| 版本 | 最优速组 · 日常 | AI组 · 默认 |
| --- | --- | --- |
| NCloud Rules | 8 条 | AI Top12，美国优先，另含欧洲、亚洲 |
| Cat Rules | 7 条，换入马来西亚 02、韩国家宽 03 | AI Top7 美国优先。另可选自动节点、日本原生-直连、韩国家宽-IEPL 03、台湾-IEPL 02、韩国固定 |

Cat 的总代理和未匹配流量默认 AI组，手动节点首选美国-IEPL 01。NCloud 保持原选择。[两家初始选择](docs/ROUTING.md#selector-defaults)

Stash 5.1 起，多节点自动组使用 [smart](https://stash.wiki/proxy-protocols/smart-group)，按实际连接表现为新连接选路，空闲时不主动测速。美国优先属于偏好，出口可能变化。Cat 的日本原生-直连、韩国家宽-IEPL 03、台湾-IEPL 02 各自优先，备选范围限 Top7。

Clash 的 Top 和最优速组每 3 分钟检查。AI 同层容差 200 ms，最优速组 50 ms。Cat 三项首选每 20 分钟检查，失效退回 Top7，确认恢复后优先原节点。连接失败可触发额外检查。全机场的「自动节点」需要在 AI组内单独选择，含香港。[节点与规则顺序](docs/ROUTING.md)

两个版本都从「手动节点」选择具体线路。两端共用 [14 个可见菜单和初始选择](docs/ROUTING.md#selector-defaults)，[规则下载](docs/UPDATES.md)可独立切换。

ChatGPT、Gemini、Claude、国产 AI、Apple 智能以及已确认的登录和共享主机走 AI组。Google 搜索、GitHub 和 X 的共享主站也受影响。健康检查无法判断账号、实际地区或模型可用性。[覆盖范围与设备核对](docs/AI-COVERAGE.md)

## 使用

- [iPhone 核对](docs/PHONE-CHECKLIST.md) · [节点缺失](docs/SUBSCRIPTION.md#更新后只有分组没有节点) · [Clash 规则集合](docs/CLASH-VERGE.md#首次启用后检查规则集合)
- [广告排查](docs/ADBLOCKING.md) · [实时连接和首次加载](docs/AI-COVERAGE.md#实时连接和首次加载) · [节点稳定性监测](docs/NODE-STABILITY.md)

## 自动更新

私人订阅建议主配置每 24 小时更新。Stash 在设置中选择周期，Clash Verge 检查自动更新和 1440 分钟间隔。GitHub 公共配置的机场默认每 24 小时刷新。远程规则和脚本每 24 小时尝试更新。GitHub 每天北京时间 12:17 计划检查需要转换的公开规则。详见[各层更新方式](docs/UPDATES.md)。

## 需求、沟通和维护源

- 统一主文档：[PROGRESS.md](PROGRESS.md)。Stash / Clash规则维护、调试结论、进度与历史共用这一份；确认需求、关键取舍、沟通和历史证据原文继续保留。
- 需求与实现规格：[AD-ARCHITECTURE](docs/AD-ARCHITECTURE.md)、[App范围](docs/APP-INVENTORY.md)、[分流](docs/ROUTING.md)、[AI覆盖](docs/AI-COVERAGE.md)。
- 来源、许可和验证证据：[SOURCES](docs/SOURCES.md)、[COMMUNITY-SOURCES](docs/COMMUNITY-SOURCES.md)、[research](research/)、[licenses](licenses/)。
- `templates/stash-main.yaml`、`templates/stash-core.stoverride`和`modules/`是生成最新版的维护源，不是另一套安装版本。`rules/`、`scripts/`是最新配置的依赖；`tools/`、`tests/`负责生成、转换和验证，四份 YAML 都需要这些依赖。
- 旧Clash独立配置、全局Merge、扩展脚本及Windows定时发布工具已退役，不再生成或提供旧入口。

实际iPhone广告效果、服务地区限制和机场可用性需设备验证，规则数量或CI通过不代表这些已验收。私人URL、节点凭据和证书不进入公开仓库。自动签到继续暂停。
