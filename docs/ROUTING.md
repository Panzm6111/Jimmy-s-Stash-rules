# Sakura Cat 与 NCloud 怎样分流和测速

**ROUTE-20261226.3** · [AI 选线](AI-COVERAGE.md) · [更新周期](UPDATES.md) · [设备检查](PHONE-CHECKLIST.md)

Meta Muse 及共用的 Meta、Facebook 登录和资源优先走 [AI组](AI-COVERAGE.md#meta-muse)。Office 和 Windows 更新服务的两个补充主机走 Microsoft，Google 账号、Firebase 认证和 RevenueCat 订阅校验走 AI组。[Stash](UPDATES.md#stash-rule-download) 和 [Clash](CLASH-VERGE.md#规则下载) 均显示「规则下载」。国内规则保留完整版。

[国内 AI 专用域名](AI-COVERAGE.md#国内-ai-直连)及其子域在远程 AI 分类之前直连，使用国内加密 DNS。其余 AI 专用 DNS 跟随 AI组。Googlevideo 优先归 YouTube，特定 Stripe 主机走总代理。两家在同一客户端共用业务分流、DNS 与广告规则。

**先看请求命中了哪条规则，再看该组选择了谁。** 以 Cat 为例，普通国内服务命中直连就结束。ChatGPT 命中 AI组，默认从 AI Top7 选一条。YouTube 默认走美国组，即使切换总代理，它也可以保持原选择。

<a id="selector-defaults"></a>

## 首次导入的默认选择

两家订阅在 Stash 和 Clash 共用以下 14 个可见菜单。具体节点随机场变化，自动选线使用各客户端支持的方式。

| 策略组 | 初始选择 |
|---|---|
| 总代理、未匹配流量 | AI组 |
| 手动节点 | Cat 美国-IEPL 01，NCloud 按机场原顺序 |
| AI组 | Cat AI Top7，NCloud AI Top12 |
| TikTok | 日本 |
| Netflix、YouTube | 美国 |
| Telegram | 自动节点 |
| Apple、Microsoft、国内直连、Adobe | DIRECT |
| 广告拦截 | REJECT |
| 规则下载 | 下载优选，[Stash 先日本后美国](UPDATES.md#stash-rule-download)，[Clash 用故障回退](CLASH-VERGE.md#规则下载) |

表中是首次加载或没有有效保存项时的默认值。两家都在「手动节点」中选线路。此前从 NCloud 总代理直接选择的单节点，请在「手动节点」里重新指定。每个请求按规则顺序单独判断，Apple 智能、专用 AI 域名等可以先命中专门规则。同一应用的登录、视频和广告可能走不同出口。

常见通用代理请求走总代理。末尾用 GEOIP CN 直连国内地址，Stash 再匹配手机广告补充，最后才进未匹配流量。看到美国出口时，先查命中的是 AI、通用代理还是兜底，再判断是否误分流。

<a id="iphone-service-health"></a>

## Cat 的日常检查

这类「Ping」通常用网页请求测可用性和响应时间。普通检查请求 Google 的空白测试页，AI 检查访问 ChatGPT 首页。结果不能代表下载速度、账号权限或对话能否一直保持。

| 对象 | Stash 5.1 新版 | Clash 新版 |
|---|---|---|
| 全机场 | 已关闭全量定时健康检查 | 每 3 分钟检查可用性 |
| AI Top7 | 每 3 分钟检查，按地区回退 | 每 3 分钟检查，按五层顺序回退 |
| 最优速组 | 每 3 分钟检查，按地区回退 | 每 3 分钟检查，容差 50 毫秒 |
| 韩国固定 | 只用韩国 03，私人版另有同名备用 | 只用韩国 03，缺线拒绝 |
| 日本原生、韩国家宽、台湾三项 AI 首选 | 每 20 分钟检查，故障退回 Top7，确认恢复后优先原线路 | 同左 |
| 手动节点里的美国-IEPL 01 | 独立检查设为 20 分钟，私人版区分在线与备用 | 单节点组设为 20 分钟 |
| 自动节点、地区组 | `url-test` 在组内测速，间隔 30 分钟，空闲时可能跳过 | 组内设 30 分钟，与机场共用检查结果 |
| 订阅下载专用组 | 不另设此组 | 每 5 分钟，服务于更新下载 |

**如何读这些时间**　各项是配置间隔。空闲策略、同一节点参加多个组、共享机场检查和失败触发都会影响实际次数。比如某地区组设为 30 分钟，节点依然可能参加每 3 分钟一次的机场检查。定时更新订阅另算，见[更新说明](UPDATES.md)。

**何时切换**　Clash 最优速组当前线路若为 100 毫秒，另一条 75 毫秒，通常继续用原线路。若另一条降到 40 毫秒，才值得切换。50 毫秒是减少来回切换的差值。原线路失效时可直接换可用线路。AI 同层容差为 200 毫秒。关键自动组建连失败可触发提前检查，具体取决于内核识别的失败类型。

**手机上的差别**　Stash 的 Top 和最优速组在当前地区仍有可用线路时保持该地区。普通地区组在本组内测速。实际恢复时间受空闲策略、设备和共享检查影响。[两端回退顺序](AI-COVERAGE.md#ai-fallback)

## 候选范围

- Cat 最优速组为香港家宽中转 01、台湾 IEPL 02、马来西亚 IEPL 02、日本原生 IEPL 01、马来西亚 IEPL 01、泰国 IEPL 01、台湾进阶 IEPL 02。Stash 依次使用香港、台湾、马来西亚、日本、泰国。两条德国 IEPL 已移出欧洲组，仍可手选。
- NCloud 最优速组为 8 条，Stash 依次使用香港、美国、日本。AI Top12 沿用本机场名单。两端共享分流目标，名单按机场分别维护。
- 自动节点可使用更大的机场范围，包含香港。需要固定某条线路时选「手动节点」里的实际节点，留意掉线后的可用性。

参考 [Stash 验收范围](STASH-CAPABILITIES.md) · [Mihomo 策略组](https://wiki.metacubex.one/config/proxy-groups/) · [健康检查实现](https://github.com/MetaCubeX/mihomo/blob/v1.19.35/adapter/provider/healthcheck.go)
