# AI组怎样选线路

**ROUTE-20261226.3** · [各业务默认出口](ROUTING.md#selector-defaults) · [手机排查](PHONE-CHECKLIST.md)

## 国内 AI 直连

豆包、千问与通义、Kimi 国内入口、腾讯元宝与混元、DeepSeek、文心、讯飞星火、智谱、扣子国内入口和秘塔等使用[明确列出的域名](../tools/stash_ai_guard.py)。内置规则优先于远程 AI 分类，使用阿里与腾讯的国内加密 DNS。即使规则集尚未下载，已列出的域名和子域仍直连。

Kimi 的 kimi.com、moonshot.cn 直连，kimi.ai、moonshot.ai 保留 AI组。千问的 qianwen.com 直连，qwen.com、qwen.ai、qwenlm.ai 保留 AI组。共用登录、海外服务和未单列的 AI 主机仍按原策略。实际请求以域名为准，切换 AI组不会改变上述直连规则。

## iPhone 遇到地区提示

Cat 可在「AI组」手选「韩国固定」，重新打开应用建立新连接。检查登录、应用接口、资源和订阅校验的最终节点。原「韩国家宽-IEPL 03」会跨地区回退。固定选项也会影响已选择 AI组的其他业务。线路故障时手动切回 Top7。

[OpenAI 网络说明](https://help.openai.com/en/articles/9247338)用于核对依赖。[MetaCubeX](https://github.com/MetaCubeX/meta-rules-dat) 与 [Sukka](https://github.com/SukkaW/Surge) 沿用现有更新流程。对照 [blackmatrix7](https://github.com/blackmatrix7/ios_rule_script/blob/master/rule/Clash/OpenAI/OpenAI.list) 仅补充精确主机 `openai-api.arkoselabs.com` 和对应 DNS。复核新增依赖时一并测试其他租户，避免整片云平台、共享 ASN 或关键词误分流。

## iPhone 小组件

Stash 保持规则模式。ChatGPT、Gemini、Claude、Grok、Muse 等应用和小组件只要通过隧道请求相同服务域名，就会使用相同的 AI 规则和 DNS。无需按小组件名称配置。普通 Apple 服务仍按 Apple 组处理。

Google 账号、Firebase 认证与令牌刷新、RevenueCat 订阅校验，以及指定的 Google 和 Cloudflare 实时通信主机会跟随 AI 组。其他应用访问这些共用主机也会使用 AI 出口。没有把整片云服务域名或全部 UDP 放入 AI 组。

核实时先看主配置已刷新，再打开小组件并检查新增连接。对 ChatGPT 可核对 `ios.chat.openai.com`、`ws.chatgpt.com` 和资源域名。小组件有时只显示已有数据或打开应用，系统也会调度刷新。看不到新连接时，不能单凭界面判断代理失败。[Apple 小组件网络说明](https://developer.apple.com/documentation/widgetkit/making-network-requests-in-a-widget-extension) · [OpenAI 网络说明](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps)

## Meta Muse

Muse 网页、移动接口、Meta 账号、Facebook 登录和共用素材都交给 AI组，DNS 跟随同一策略。普通 Facebook 访问相同域名也会走 AI组。Instagram 的账号中心和 Graph 接口同样优先，其余 Instagram 流量保留原分流。广告拦截在通用 Facebook 域名规则之前。

排查时同时看 `hatch-api.meta.ai`、`graph.meta.ai`、`ar.graph.meta.com` 和 `graph.facebook.com` 的新连接。官网能打开只证明网页入口可达。登录、发消息和收到回复要用应用实测。同一地区内可能换线，机场也可能更换出口 IP。

**默认仍为 AI Top7。** Cat 的「AI组」是手动菜单，选哪一项就交给那一项选线路。它自己不轮流测速，也不会在六个选项间自动跳转。

## Cat 的六个选项

| 选项 | 可以选到的线路 |
|---|---|
| AI Top7 | 美国进阶中转 01、美国进阶 IEPL 02、英国 IEPL 02、英国 IEPL 01、意大利 IEPL 02、马来西亚 IEPL 01、韩国家宽 IEPL 02。优先美国，不含香港 |
| 自动节点 | 机场的更大范围，包括香港。六个选项中只有这项包含香港节点 |
| 日本原生-直连 | 日本这条优先，另有 Top7 可选。「直连」是机场节点名，仍走代理 |
| 韩国家宽-IEPL 03 | 韩国这条优先，另有 Top7 可选 |
| 台湾-IEPL 02 | 台湾这条优先，另有 Top7 可选 |
| 韩国固定 | 只用韩国家宽-IEPL 03，失效时需手选 Top7。私人 Stash 可用同名启动备用，机场仍可能更换 IP |

NCloud 使用自己的 AI Top12 或自动节点，保留原名单。识别到的 AI 请求和专用 DNS 沿用同一 AI组选择。不同连接的最终出口仍可能不同。

<a id="ai-fallback"></a>

## 两端的回退顺序

「AI组」是手动菜单。Top 内所有线路失效时，不会自动转到全机场。Cat 的三个首选项在首选线路失效后才回退到 Top7，确认恢复后优先原线路。需要始终限定韩国时，选择「韩国固定」。

**Stash** 使用有序 `fallback`。同层多条线路用 `url-test` 选线，AI 组内的容差为 200 ms。Cat 的两条英国线路分成两层，按顺序使用。当前地区全部失效才进入下一个地区，后备地区更快也不会触发跨区。

| 版本 | Stash 从左向右回退 |
| --- | --- |
| Cat Top7 | 美国两条 → 英国 02 → 英国 01 → 意大利 02 → 马来西亚 01 → 韩国家宽 02 |
| NCloud Top12 | 美国六条 → 德国 → 西班牙 → 英国 B → 台湾 B、D 同层 → 日本 A |

Top 的检查间隔设为 180 秒，三个单节点首选项设为 1,200 秒。同一节点可能共享检查结果。恢复时间取决于设备和实际检查，已建立的连接可能继续沿用旧线路。健康检查无法判断账号限制或每次业务请求是否成功。

**Clash** 使用各自的回退层级。NCloud 分三层。

| 顺序 | 组内按完整名称匹配的候选 | 使用条件 |
| --- | --- | --- |
| 1 · 美国优先 | 美国 A、美国 B、美国 C、美国 E、美国 H、美国 I | 有可用美国线路时优先使用 |
| 2 · 欧洲后备 | 德国、西班牙、英国 B | 美国组不可用 |
| 3 · 亚洲后备 | 台湾 B、台湾 D、日本 A | 美国和欧洲组均不可用 |

Clash 的 Cat Rules 分五层。欧洲三条线路各占一层，亚洲两条合在最后一层。

| 顺序 | 候选 | 切换条件 |
| --- | --- | --- |
| 1 · 美国 | 美国进阶中转 01、美国进阶 IEPL 02 | 两条均失效再进欧洲 |
| 2 · 英国首选 | 英国 IEPL 02 | 美国组不可用 |
| 3 · 英国后备 | 英国 IEPL 01 | 英国 02 也失效 |
| 4 · 意大利 | 意大利 IEPL 02 | 两条英国线路都失效 |
| 5 · 亚洲 | 马来西亚 IEPL 01、韩国家宽 IEPL 02 | 美国和欧洲都不可用 |

Clash 两版候选池均是隐藏的 `url-test`，只在本组内比较延迟，容差 200 毫秒。只要前一组健康，后备组即使更快也不会触发切换。健康检查确认美国组恢复后，新连接优先回到美国。具体名单随主配置维护，机场更新只会改变匹配到的成员和参数。

Clash 的 Top 和最优速组每 3 分钟检查。AI 同层容差 200 ms，最优速组 50 ms。Cat 三项首选每 20 分钟检查，失效退回 Top7，确认恢复后优先原节点。连接失败可触发额外检查。AI 入口要求 HTTP 200，通用检查要求 HTTP 204。共享节点可能同时被其他组检查，周期不能用来承诺恢复时长。

## 实时连接和首次加载

先看 AI组选择、实际命中规则和最终节点，再对照故障发生时间。DNS 解析、网页能打开、能登录、长对话或语音保持是不同环节。换线主要帮助后续新连接，已经断开的请求可能需要重试。遇到账号提示或服务端拒绝，单靠切换节点不一定有效。

完整规则集尚未载入时，主配置里的关键域名先起作用。待资源更新后检查规则集是否非空。只刷新节点或规则集时，策略组结构仍可能保留旧版。

[日常检查频率](ROUTING.md#iphone-service-health) · [Mihomo 故障转移](https://wiki.metacubex.one/config/proxy-groups/fallback/)
