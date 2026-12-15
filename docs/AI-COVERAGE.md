# AI 分流与设备核对

ROUTE-20261215.2 保留一个 AI 入口。Stash 显示为 `AI组`，Clash 显示为 `Jimmy · AI组`。在规则模式下，总代理、手动节点、旧的海外AI或 GeminiClaude 选择都不能改变这些规则的目标。

### 在 AI组中选择测速范围

| 选项 | 候选范围 | 怎样使用 |
| --- | --- | --- |
| AI top8（默认） | 美国 A、美国 B、美国 C、美国 E、美国 D、美国 H、美国 G、美国 I | 按本轮连接成功率选出的非香港前八名。池内自动测速，名单随主配置维护 |
| 自动节点 | 现有全机场测速池，含香港 | 遇到故障时手动选择。恢复后手动切回 AI top8，客户端可能记住上次选择 |

两端都从 AI组进入，Clash 下的两个选项也有 `Jimmy · ` 前缀。此临时方案取代美、新、日顺序回退。默认池只匹配列出的完整名称，空池保留拒绝策略。不会自动跨到全机场。机场改名会减少可用成员，若全部探测失败，内核仍可能重试池内节点。

两个池均由客户端自动选线，测速容差设为 50 毫秒。Stash 的 AI top8 每 3 秒检查 ChatGPT 入口，同名节点在各池共享健康结果。Clash 的 AI top8 每 60 秒检查 ChatGPT 入口并要求 HTTP 200，机场通用探测要求 HTTP 204。切到全机场可扩大范围，不能保证服务登录成功。

AI 业务、登录、令牌刷新和对应的加密 DNS 共用选择。切换后请用新连接核对，已建立的连接可能继续走旧出口。自动测速不锁定账号会话、实际出口 IP 或服务判定的地区。

## 发布配置引用的来源

| 内容 | 来源和更新方式 |
| --- | --- |
| 海外 AI、国内 AI、Apple 智能 | 两端每 24 小时尝试直接刷新 MetaCubeX 三份完整分类。[海外 AI](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ai-!cn.yaml) · [国内 AI](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ai-cn.yaml) · [Apple 智能](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/apple-intelligence.yaml) |
| AI 补充 | 每日云端转换 Sukka 已维护的域名规则，排除 openai 和 Google AI Studio 两条全文关键词。保留具体主机和后缀，并在主配置中为 [Azure OpenAI](https://learn.microsoft.com/en-us/azure/ai-foundry/model-inference/concepts/endpoints?tabs=python) 补充 openai.azure.com。Google 的共享验证路径由主机级规则覆盖。[上游清单](https://github.com/SukkaW/Surge/blob/master/Source/non_ip/ai.conf) |
| ChatGPT 语音 | 每日检查 OpenAI 官方地址，生成精确公网 IP 规则，处理纯 IP 连接。来源格式、地址范围或变化量超出规则时停止该次发布。[官方地址](https://openai.com/chatgpt-voice.json) |
| 登录、验证、连接器及共享主机 | 主配置补上已核对的专用与共享主机，例如 Google、微软和 Apple 登录，WorkOS、hCaptcha、Cloudflare 验证、Copilot、Firefly、Grammarly 与本项目使用的连接器。[ChatGPT](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) · [Claude](https://code.claude.com/docs/en/network-config) · [GitHub Copilot](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference) · [Apple](https://support.apple.com/en-us/101555) |

局域网例外保留优先。接下来先匹配 AI，再检查系统直连、广告、社交平台、国内分类与最终兜底。远程 AI 规则集尚未取到时，随本版主配置分发的域名和语音 IP 快照继续分流。更新规则集可获取新增条目，清除过期的内联后备需要刷新主配置。直订域名源的离线快照在维护者复核后更新。[快照与更新分工](../research/subscription-plan.json)

域名规则对同一主机上的全部路径生效。Google AI 搜索与普通搜索共用 `google.com`、`www.google.com`，Copilot 与普通 GitHub 使用 GitHub 主站，X 上的 Grok 与普通 X 使用 X 主站。这些已确认的共享主机均进 AI组。普通业务使用相同登录、支付、验证或 Apple 定位入口时也会共用该出口。[Google AI 搜索](https://support.google.com/websearch/answer/16011537) · [X 上的 Grok](https://help.x.com/en/using-x/about-grok)

Google 登录页 `accounts.google.com` 与令牌交换、刷新主机 `oauth2.googleapis.com` 及其 DNS 都进入 AI组。其他应用在本机通过这个主机使用普通 Google OAuth 时，也会跟随 AI 出口。这里只增加该精确主机，其他 Google API 和公共 CDN 沿用各自规则。[Google OAuth 令牌交换和刷新](https://developers.google.com/identity/protocols/oauth2/web-server)

<a id="stash-ai-dns-与地区报错2026-11-08"></a>

## 加密 DNS 与实际出口

两端为 AI 域名分类及明确主机配置 1.1.1.1、8.8.8.8 的加密 DNS，通过 AI组发起。机场节点自己的域名单独解析，避免连接代理时循环依赖。Stash iOS 3.6+ 使用 `follow-rule`，Clash 绑定具名代理组。语音 IP 规则使用 `no-resolve`。[Stash DNS](https://stash.wiki/features/dns-server) · [Mihomo DNS](https://wiki.metacubex.one/en/config/dns/)

1. 在设备刷新并应用**原主订阅**，核对文件头为 **ROUTE-20261215.2**，使用规则模式。保留私人机场，检查私人覆写是否覆盖分流、DNS 或策略组。
2. 等候规则集更新，重新打开 AI 应用并新建连接。旧的长连接可能继续使用原出口。
3. 在连接记录看业务域名、命中策略与最终节点。例如 ChatGPT 的 `ws.chatgpt.com`、Claude 的 `api.anthropic.com`、Gemini 的 `generativelanguage.googleapis.com` 应当收敛到同一 AI组。若发现香港，先检查是否选中了全机场。默认池出现香港出口或出现意外直连时，核对规则模式、主配置版本、私人覆写和机场出口。

公开清单无法预知厂商新增的域名、定制企业网关或客户端自行绕过代理的流量。机场也可能依目标服务改变实际出口。名称白名单可限制选线，无法锁定机场此后提供的出口 IP、服务商地区判断或账号风控结果。
