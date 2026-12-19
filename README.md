# Jimmy 的 Stash 与 Clash 规则

**ROUTE-20261219.2** 将三个实时中继域名后缀的匹配提前到远程规则集之前。[实时连接和首次加载](docs/AI-COVERAGE.md#实时连接和首次加载)

按机场和客户端复制表中对应链接。原有地址继续有效，已订阅的设备刷新对应主配置即可。首次使用 Cat Rules 时另建配置并关联自己的私人机场。两个版本各自使用自己的节点名单。

| 版本 | Stash | Clash Verge |
| --- | --- | --- |
| NCloud Rules | [下载 stash.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash.yaml) | [下载 clash-verge-auto.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-auto.yaml) |
| Cat Rules | [下载 stash-cat.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash-cat.yaml) | [下载 clash-verge-cat.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-cat.yaml) |

| 版本 | 最优速组 · 日常 | AI组 · 默认 |
| --- | --- | --- |
| NCloud Rules | 8 条 | AI Top12，依次为美国、欧洲、亚洲 |
| Cat Rules | 7 条，不含印度 | AI Top7，依次为美国、欧洲、日本。欧洲按挪威 01、英国 02、挪威 02 回退 |

总代理、YouTube 和 Telegram 默认最优速组，Netflix 默认美国。最优速组的切换容差为 50 ms，AI Top 组内为 200 ms。只在当前层失效后才进入下一层，恢复后优先回到前一层。AI组可手动选择全机场的「自动节点」，含香港，使用后需手动切回 Top。两者不自动互换。[节点与规则顺序](docs/ROUTING.md)

TikTok 默认选 AI组，可改选自动节点、日本、台湾、香港、新加坡、欧洲。两个版本都能从手动节点选择任一有效线路。Cat 的总代理还列出六个常用地区、六个大区，不展开单节点。

ChatGPT、Gemini、Claude、国产 AI、Apple 智能以及已确认的登录和共享主机走 AI组。Google 搜索、GitHub 和 X 的共享主站也受影响。健康检查无法判断账号、实际地区或模型可用性。[覆盖范围与设备核对](docs/AI-COVERAGE.md)

## 使用

- [Stash 导入](docs/SUBSCRIBE.md)时关联设备上的私人机场覆写，保留自有证书并刷新“机场”。如仅看到分组，请查看[节点排查](docs/SUBSCRIPTION.md#更新后只有分组没有节点)。
- [Clash Verge 导入](docs/CLASH-VERGE.md)时将对应地址作为完整远程配置，建议开启 1440 分钟自动更新。私人机场与启动后备放在对应配置的私人 Merge。两套配置不要共用含节点的缓存或全局规则快照。
- 两套规则共用分流、DNS、广告规则及更新流程。Stash 保留 HTTP 改写和脚本，Clash 做域名拦截。切换版本后检查机场名称、AI组、总代理和历史手选。

## 自动更新

Stash 直订 29 份上游规则，Clash 直订 28 份。客户端每 24 小时尝试刷新。另有 7 份来源由 GitHub 每天北京时间 12:17 计划转换，有变化并通过检查后发布。策略组、内联后备和规则顺序随主配置更新。[更新说明](docs/UPDATES.md)

## 需求、沟通和维护源

- 统一主文档：[PROGRESS.md](PROGRESS.md)。Stash / Clash规则维护、调试结论、进度与历史共用这一份；确认需求、关键取舍、沟通和历史证据原文继续保留。
- 需求与实现规格：[AD-ARCHITECTURE](docs/AD-ARCHITECTURE.md)、[App范围](docs/APP-INVENTORY.md)、[分流](docs/ROUTING.md)、[AI覆盖](docs/AI-COVERAGE.md)。
- 来源、许可和验证证据：[SOURCES](docs/SOURCES.md)、[COMMUNITY-SOURCES](docs/COMMUNITY-SOURCES.md)、[research](research/)、[licenses](licenses/)。
- `templates/stash-main.yaml`、`templates/stash-core.stoverride`和`modules/`是生成最新版的维护源，不是另一套安装版本。`rules/`、`scripts/`是最新配置的依赖；`tools/`、`tests/`负责生成、转换和验证，四份 YAML 都需要这些依赖。
- 旧Clash独立配置、全局Merge、扩展脚本及Windows定时发布工具已退役，不再生成或提供旧入口。

实际iPhone广告效果、服务地区限制和机场可用性需设备验证，规则数量或CI通过不代表这些已验收。私人URL、节点凭据和证书不进入公开仓库。自动签到继续暂停。
