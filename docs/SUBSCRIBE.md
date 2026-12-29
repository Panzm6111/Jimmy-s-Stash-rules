# Stash 接入

**ROUTE-20261226.3** · 按 Stash 5.1 及以上核对。

**使用私人单链接时直接[导入主配置](QUICKSTART.md#已有私人单链接)**。下面的覆写只适用于 GitHub 公共地址。

## 接入公共配置

1. 从[公共配置表](../README.md#github-公共配置)复制对应机场的 Stash 地址，作为远程配置下载。
2. 将[机场占位模板](../examples/private-provider.stoverride)保存为本地覆写。在设备上用自己的机场订阅地址替换 `https://example.invalid/REPLACE_ON_DEVICE`，保留名称「机场」。不要用远程空模板自动覆盖已填的内容。
3. 关联并启用这份覆写。查看合并结果，确认机场地址已替换、节点有成员，再启用规则模式。
4. [检查远程资源](PHONE-CHECKLIST.md)。普通代理无需安装证书，启用 HTTPS 去广告专项时才需要按[广告说明](ADBLOCKING.md)核对 HTTP、解密和自己的证书。

## 更新与选线

Cat 的 AI组按顺序提供 AI Top7、自动节点、日本原生-直连、韩国家宽-IEPL 03、台湾-IEPL 02、韩国固定。空白设备先等资源载入，再检查节点及备用列表。公版空组不能保证阻断。界面、冷启动和后台刷新需在设备核对。

Stash 的 AI Top 与最优速组按地区回退。Cat 的三个首选项只在指定线路失效后退至 Top7，确认恢复后优先原节点。「韩国固定」不跨区。全机场应急需手动选择「自动节点」，范围含香港。恢复后手动切回 Top。[双端差异](AI-COVERAGE.md#ai-fallback)

更新原主配置即可保留原接入方式，随后检查「规则下载」、AI组、总代理及业务组手选。各项用途见[分流说明](ROUTING.md)。主配置自动更新与规则、节点各有周期，详见[更新说明](UPDATES.md)。

<a id="已启动但打不开网页或出现dns证书错误"></a>

## 已启动但打不开网页或出现 DNS 证书错误

先看「机场」最近是否下载成功，再看规则集和设备时间。若仅某个服务失败，区分域名解析、代理建连、证书校验和服务端拒绝。检查是否仍叠加旧配置或无关覆写。不要关闭证书验证来掩盖错误。

[节点排查](SUBSCRIPTION.md) · [Stash 服务提供商订阅](https://stash.wiki/features/service-provider-subscription) · [回退顺序](AI-COVERAGE.md#ai-fallback)
