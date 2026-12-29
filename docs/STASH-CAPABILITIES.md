# Stash 功能与验收范围

`ROUTE-20261226.3` 面向 Stash 5.1 及以上。手机补充为 `MOBILE-AD-20261102.1`，脚本为 `AD-20261221.1`。按用途核对以下项目。

| 功能 | 本项目怎样用 | 验收时看什么 |
|---|---|---|
| [托管配置](https://stash.wiki/features/service-provider-subscription)和[代理集](https://stash.wiki/proxy-protocols/proxy-providers) | 私人订阅直接导入，公版由本机接入机场 | 正在启用的版本、在线成员、更新时间和备用来源 |
| 有序回退与测速 | AI Top、最优速组和下载优选按地区回退，普通地区组使用 `url-test`。国内 AI 专用域名和 DNS 直连 | [顺序与周期](AI-COVERAGE.md#ai-fallback)、空组行为、真实故障及恢复时间 |
| [规则集](https://stash.wiki/rules/rule-set) | 外部资源与内联规则并用 | 资源条数、更新时间和实际命中顺序 |
| [HTTP 改写](https://stash.wiki/en/http-engine/rewrite) | 只处理明确主机和路径，按需启用 HTTPS 解密 | 证书信任、命中记录、广告和正常业务的真实表现 |
| [响应处理](https://stash.wiki/en/script/rewrite-requests)与[脚本更新](https://stash.wiki/en/script/manage-script) | 12 个响应脚本及 1 个手动自检，异常内容优先保留 | 脚本版本、是否执行、数据完整性和应用表现 |

## 能确认到哪一步

1. 静态验证检查语法、名单、匹配与脚本样例。
2. 设备读回可以确认加载版本、选择和规则集条数。
3. 具体业务仍要结合实际请求。仅看自检计数无法证明开屏广告已消除，登录、消息、交易和播放也要独立判断。

自动签到继续暂停。保留维护源，无需在手机上设置定时签到。私人接入、证书、授权与临时诊断互相独立。

[手机排查](PHONE-CHECKLIST.md) · [广告处理](ADBLOCKING.md) · [技术附录](AD-ARCHITECTURE.md)
