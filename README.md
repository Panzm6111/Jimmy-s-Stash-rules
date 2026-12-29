# Stash 与 Clash 分流规则

**ROUTE-20261226.3** · [第一次使用](docs/QUICKSTART.md) · [分流与测速](docs/ROUTING.md) · [AI 选线](docs/AI-COVERAGE.md) · [配置版本](https://github.com/Panzm6111/Jimmy-s-Stash-rules/commit/ff780a0d43bb76fb4da0eb906e59f502b95dbb00)

## 选择导入方式

**已有私人单链接**　按机场和客户端选一个地址，作为远程主配置导入。节点与规则一起接入，无需覆写或 Merge。已在使用时刷新原链接即可。请妥善保管链接、二维码及下载的文件。

### GitHub 公共配置

公共配置提供规则、DNS 和策略组。节点由本人在设备接入，见 [Stash 覆写](docs/SUBSCRIBE.md) 或 [Clash 卡片 Merge](docs/CLASH-VERGE.md)。

| 机场 | Stash 5.1 及以上 | Clash Verge |
|---|---|---|
| Sakura Cat | [stash-cat.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash-cat.yaml) | [clash-verge-cat.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-cat.yaml) |
| NCloud | [stash.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash.yaml) | [clash-verge-auto.yaml](https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-auto.yaml) |

## 现行选线

Cat 默认 AI Top7，NCloud 默认 AI Top12。Stash 按地区、Clash 按层级回退。当前层仍有可用线路就留在本层。全机场「自动节点」包含香港，只在手选时接管。Cat 另有三个首选和「韩国固定」，其中固定项不会跨区。[两端顺序与差异](docs/AI-COVERAGE.md#ai-fallback)

## 常用入口

| 想了解什么 | 去哪里看 |
|---|---|
| 哪些请求直连，怎么换地区，多久测一次 | [分流和测速](docs/ROUTING.md) · [AI 首选与地区回退](docs/AI-COVERAGE.md) |
| 更新后没节点，部分网站打不开 | [更新周期](docs/UPDATES.md) · [节点排查](docs/SUBSCRIPTION.md) · [手机检查](docs/PHONE-CHECKLIST.md) |
| 广告没拦住，或正常功能受影响 | [广告处理](docs/ADBLOCKING.md) · [应用清单](docs/APP-INVENTORY.md) |
| 如何修改或复核 | [维护流程](docs/MAINTENANCE.md) · [测量说明](docs/NODE-STABILITY.md) · [来源与许可](docs/SOURCES.md) · [第三方许可](licenses/) |
