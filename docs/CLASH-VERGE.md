# Clash Verge 使用方法

本机连续3–5天记录实际使用节点、AI组切换与分时段表现，见[实际使用观察](CLASH-MONITOR.md)。这是可选的本地监控工具，不是新的订阅入口。

## 完整自动订阅（推荐）

按机场选一个地址。原链接对应 NCloud Rules。切换机场时单独关联相应的私人配置。

**NCloud Rules**

```text
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-auto.yaml
```

**Cat Rules**

```text
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/clash-verge-cat.yaml
```

NCloud 有 26 个与 Stash 对应的策略组，Cat 有 33 个。两版各有 1 个额外的隐藏下载回退组和 38 个规则集。AI 业务统一进入 Jimmy · AI组。TikTok 手选七个组，默认 AI组。[当前分流](ROUTING.md)

从手动节点选择机场节点，NCloud 的总代理也直接列出单节点。手动节点仅列机场单节点，移除默认占位组。刷新原主订阅后，仍有效的旧手选可能保留。可在代理页核对业务出口，并解除自动池旧图钉。

`Jimmy · AI组` 默认使用各自的 Top。NCloud Top12 按美国、欧洲、亚洲顺序回退。Cat Top7 按美国、欧洲、日本顺序回退，欧洲依次使用挪威 01、英国 02、挪威 02。美国组恢复后优先切回。隐藏测速组每 60 秒检查 ChatGPT 入口，要求 HTTP 200，组内容差 200 ms。后备组延迟更低不会触发跨区切换。

需要应急时手动选 `Jimmy · 自动节点`，该组含香港，使用全机场通用 HTTP 204 测速。恢复后手动切回。Google 登录与令牌刷新域名及其 DNS 同组，普通应用访问相同的 Google OAuth 主机也受影响。[节点名单及边界](AI-COVERAGE.md)

最优速组和普通地区组使用通用 HTTP 204，容差 50 ms。TikTok 只列 AI组、自动节点、日本、台湾、香港、新加坡、欧洲，组间不会比较延迟。

与 Stash 共享 [43 个广告专用主机](../rules/app-ads.yaml)和网络校时分类。请刷新原主订阅和规则集。Clash 继续使用独立的基础广告集，不加载 Stash 的解密、改写或脚本。

小红书、抖音和东方财富使用上游直连分类。抖音与 TikTok 同时明确收录的域名优先走 `Jimmy · TikTok`，目前为 `snssdk.com` 及其子域。抖音也可能通过该出口访问共享接口。抖音专用主机继续直连，TikTok 专属广告继续走广告拦截。[分流说明](ROUTING.md)

主订阅另含东方财富的 8 个域名后缀和 21 个国内常用业务的精确主机，覆盖部分行情、支付、评论和图片请求。上游分类临时缺失时，这些请求仍能在基础广告和未匹配流量之前命中直连。

### 首次启用后检查规则集合

在「规则 → 规则集合」中核对加载时间和条数。Clash Verge Rev 2.6.0 的服务模式使用独立的运行目录，用户目录存在文件不能证明内核已载入。若条数为零且没有有效更新时间，可只重试空集合，成功后核对条数。采用手动更新时，已载入的集合无需随之刷新。[服务模式的缓存处理](https://github.com/clash-verge-rev/clash-verge-rev/blob/v2.6.0/crates/clash-verge-runtime-bundle/src/lib.rs#L240-L320)

### 已使用“Jimmy 全自动”

保留原卡片与私人 Merge，刷新原主订阅并核对 `ROUTE-20261219.2`。建议主订阅每 1440 分钟自动更新。公共配置要求机场每 6 小时、规则集每 24 小时尝试刷新。私人 Merge 若覆写了机场间隔，以设备最终配置为准。仅刷新机场或规则集无法取得新的策略组结构。

### 首次接入

1. 导入上面的URL，并开启1440分钟自动更新。保留原可用配置作为设备备份。
2. 在这张卡片的私人Merge中保留原机场URL、私人节点启动后备、DNS及个人设置。私人Merge不放Jimmy的rules、proxy-groups、rule-providers。
3. 全局Merge中不再粘贴旧Jimmy路由；已有其他个人设置时只移除旧Jimmy结构，不清空无关设置。
4. 由用户选择何时应用，避免切换影响当前网络。查看“代理集 → 机场”的节点数及成功时间，再核对软件出口。

若机场必须经代理才能下载，可在可信本机用原机场配置生成私人启动后备：

```text
python -X utf8 tools/prepare_clash_bootstrap.py --airport <原机场本地YAML> --merge <私人Merge> --output <新的本地私人文件>
```

输出包含节点凭据，只留本机，不上传GitHub或第三方转换站。工具保留节点和个人设置，移除旧固定下载代理；公共配置使用隐藏fallback组自动选择可用出口，60秒通用健康检查，不固定依赖某一个日本节点。

下载失败时，首次无缓存需要先有本机后备。已有后备和缓存的保留行为已做Mihomo模拟，真实机场是否可用仍取决于网络、节点与账号。代理组的HTTPS测速不代表TikTok/AI一定可用。

## 已退役入口

旧独立Clash配置、全局Merge文件和扩展脚本已删除，不再提供第二套配置或兼容下载地址。历史讨论与验收证据保留在[PROGRESS](../PROGRESS.md)和[research](../research/)，其中旧路径与旧节点数按当时日期解读。

来源与更新边界见[社区来源](COMMUNITY-SOURCES.md)及[更新说明](UPDATES.md)。
