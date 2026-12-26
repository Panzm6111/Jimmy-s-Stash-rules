# AI 分流与设备核对

ROUTE-20261226.3 保留一个海外 AI 入口。两端显示为 `AI组`。规则模式下，已列出的国内 AI 域名独立直连。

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

排查时同时看 `hatch-api.meta.ai`、`graph.meta.ai`、`ar.graph.meta.com` 和 `graph.facebook.com` 的新连接。官网能打开只证明网页入口可达。登录、发消息和收到回复要用应用实测。同地区内换线或机场更换出口时，即使组名不变，IP 也可能变化。

## 实时连接和首次加载

ChatGPT 和 Codex 的主连接、文件和实时中继先按主配置中的域名匹配。局域网例外仍然优先。两个机场均把 `chatgpt.livekit.cloud`、`turn.livekit.cloud`、`host.livekit.cloud` 及其子域提前到远程规则集之前。其余 LiveKit 域名维持原有规则。专用 DNS 与业务连接仍使用同一 AI 选择。

| 需要核对的连接 | 核对方法 |
| --- | --- |
| Codex 模型流、ChatGPT 会话通知 | 本机 Codex 沿用 HTTPS 流式传输（SSE）。分别核对模型请求和 `ws.chatgpt.com` 等会话连接。其他功能仍可能使用 WebSocket，按实际连接判断。[OpenAI 网络建议](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) |
| 语音与实时中继 | 有主机名时检查域名和 AI 解析器。纯 IP 连接按官方语音地址表和主配置内的精确后备地址检查，保留 `no-resolve`。没有设置全局 UDP 放行。 |
| 规则加载 | 主配置更新会带入内联规则。远程集合为空时，先查对应主机或地址是否已有内联规则，再核对集合更新时间和条数。[按订阅来源核对节点](UPDATES.md#建议更新频率) |

这些检查只能确认分流。Skydive 的实际媒体线路要以当次连接为准，动作速度、模型档位及 Codex 本机传输选项由客户端控制。

### 在 AI组中选择测速范围

| 选项 | 候选范围 | 怎样使用 |
| --- | --- | --- |
| AI Top12（NCloud 默认） | 6 条美国、3 条欧洲后备、3 条亚洲后备，不含香港 | 美国优先，后续地区顺序见下表 |
| AI Top7（Cat 默认） | 美国 2 条、欧洲 3 条、亚洲 2 条 | 美国优先，英国 02 先于英国 01 |
| 自动节点 | 全机场测速池，含香港 | 手动应急，用完要手动切回对应 Top。客户端可能记住上次选择 |
| 韩国固定（Cat） | 仅韩国家宽-IEPL 03 | 不跨线回退。故障时手选 Top7。私人 Stash 可使用同名启动备用，机场可能更换 IP |
| Cat 独立手选 | 日本原生-直连、韩国家宽-IEPL 03、台湾-IEPL 02 | 各优先同名代理，备选限 Top7。日本原生-直连不等于 DIRECT |

<a id="ai-fallback"></a>

### 两端的回退顺序

「AI组」是手动菜单。Top 内所有线路失效时，不会自动转到全机场。Cat 的三个首选项在首选线路失效后才回退到 Top7，确认恢复后优先原线路。需要始终限定韩国时，选择「韩国固定」。

**Stash** 使用有序 `fallback`。同层多条线路用 `url-test` 选线，AI 组内容差为 200 ms。Cat 的两条英国线路分成两层，按顺序使用。当前地区全部失效才进入下一个地区，后备地区更快也不会触发跨区。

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

主配置内置域名和对应的 DNS 策略，包括 Google AI 编程入口、Antigravity、Qwen 和 Tabbit。规则集暂不可用时，这批目标仍有本地匹配。实际 DNS 服务器无法连接时仍可能解析失败。ChatGPT 入口探测无法证明 ChatGPT 与 Gemini 的服务、账号或地区可用性。

Clash 精选池在没有候选时使用 REJECT。Stash 需先核对机场是否加载、节点名称是否仍匹配。空池、全部失效和恢复后的实际选线需在设备上验证。

**Gemini 验证范围**　12 月 21 日用隔离内核核对首页和应用入口。旧探测器的单字段上限小于实际响应头，可能把可达网页记成传输异常。新版允许单字段 64 KiB，解析异常单列。只验证网页响应，模型对话、账号和地区资格需另验。

已分配到 AI组的业务、登录、令牌刷新和对应的加密 DNS 共用选择。切换后请用新连接核对，已建立的连接可能继续走旧出口。自动测速不锁定账号会话、实际出口 IP 或服务判定的地区。

## 发布配置引用的来源

| 内容 | 来源和更新方式 |
| --- | --- |
| 海外 AI、国内 AI、Apple 智能 | 两端每 24 小时尝试直接刷新 MetaCubeX 三份完整分类。[海外 AI](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ai-!cn.yaml) · [国内 AI](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ai-cn.yaml) · [Apple 智能](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/apple-intelligence.yaml) |
| AI 补充 | 每日云端转换 Sukka 已维护的域名规则，排除 openai 和 Google AI Studio 两条全文关键词。保留具体主机和后缀，并在主配置中为 [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-foundry/model-inference/concepts/endpoints?tabs=python) 补充 openai.azure.com。Google 的共享验证路径由主机级规则覆盖。[上游清单](https://github.com/SukkaW/Surge/blob/master/Source/non_ip/ai.conf) |
| ChatGPT 语音 | 每日检查 OpenAI 官方地址，生成精确公网 IP 规则，处理纯 IP 连接。来源格式、地址范围或变化量超出规则时停止该次发布。[官方地址](https://openai.com/chatgpt-voice.json) |
| 登录、验证、连接器及共享主机 | 主配置补上已核对的专用与共享主机，例如 Google、微软和 Apple 登录，WorkOS、hCaptcha、Cloudflare 验证、Copilot、Firefly、Grammarly 与本项目使用的连接器。[ChatGPT](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) · [Claude](https://code.claude.com/docs/en/network-config) · [GitHub Copilot](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference) · [Apple](https://support.apple.com/en-us/101555) |

局域网例外保留优先。接下来先匹配明确的国内 AI 直连域名及其余 AI 规则，再检查系统直连、广告、社交平台、国内分类与最终兜底。远程 AI 规则集尚未取到时，随本版主配置分发的域名和语音 IP 快照继续分流。更新规则集可获取新增条目，清除过期的内联后备需要刷新主配置。直订域名源的离线快照在维护者复核后更新。[快照与更新分工](../research/subscription-plan.json)

域名规则对同一主机上的全部路径生效。Google AI 搜索与普通搜索共用 `google.com`、`www.google.com`，Copilot 与普通 GitHub 使用 GitHub 主站，X 上的 Grok 与普通 X 使用 X 主站。这些已确认的共享主机均进 AI组。普通业务使用相同登录、支付、验证或 Apple 定位入口时也会共用该出口。[Google AI 搜索](https://support.google.com/websearch/answer/16011537) · [X 上的 Grok](https://help.x.com/en/using-x/about-grok)

Google 登录页 `accounts.google.com` 与令牌交换、刷新主机 `oauth2.googleapis.com` 及其 DNS 都进入 AI组。其他应用在本机通过这个主机使用普通 Google OAuth 时，也会跟随 AI 出口。这里只增加该精确主机，其他 Google API 和公共 CDN 沿用各自规则。[Google OAuth 令牌交换和刷新](https://developers.google.com/identity/protocols/oauth2/web-server)

<a id="stash-ai-dns-与地区报错2026-11-08"></a>

## 加密 DNS 与实际出口

上述国内直连域名使用国内加密 DNS。其余 AI 域名分类及明确主机使用 1.1.1.1、8.8.8.8 的加密 DNS，通过 AI组发起。机场节点自己的域名单独解析，避免连接代理时循环依赖。本版 Stash iOS 5.1+ 使用 `follow-rule`，Clash 绑定具名代理组。语音 IP 规则使用 `no-resolve`。[Stash DNS](https://stash.wiki/features/dns-server) · [Mihomo DNS](https://wiki.metacubex.one/en/config/dns/)

1. 在设备刷新并应用**原主订阅**，核对文件头为 **ROUTE-20261226.3**，使用规则模式。保留私人机场，检查私人覆写是否覆盖分流、DNS 或策略组。
2. 查看 `AI组` 当前选择，日常使用对应的 `AI Top12` 或 `AI Top7`。如果客户端保留了上次应急选择，需手动切回。等候规则集更新，重新打开 AI 应用并新建连接。旧的长连接可能继续使用原出口。
3. 在连接记录看业务域名、命中策略与最终节点。例如 ChatGPT 的 `ws.chatgpt.com`、Claude 的 `api.anthropic.com`、Gemini 的 `generativelanguage.googleapis.com` 应当收敛到同一 AI组。若发现香港，先检查是否选中了全机场。默认池出现香港出口或出现意外直连时，核对规则模式、主配置版本、私人覆写和机场出口。

公开清单无法预知厂商新增的域名、定制企业网关或客户端自行绕过代理的流量。机场也可能依目标服务改变实际出口。名称白名单可限制选线，无法锁定机场此后提供的出口 IP、服务商地区判断或账号风控结果。
