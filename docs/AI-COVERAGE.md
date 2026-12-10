# AI 分流与设备核对

ROUTE-20261210.2 将两端识别到的 AI 连接直接交给同一个自动测速组。Stash 显示为 `AI组`，Clash 显示为 `Jimmy · AI组`。在规则模式下，总代理、手动节点、旧的海外AI或 GeminiClaude 选择都不能改变这些规则的目标。

机场候选按八个全名精确匹配：美国 C、美国 B、美国 D、美国 A、美国 E、新加坡 B、日本 B、新加坡 A。容差 350 ms。若机场删光或改名，配置的空池后备为 REJECT。Mihomo 支持 `empty-fallback`，Stash 保留显式 REJECT 成员。手机空池行为须在 Stash 原生环境确认。

## 发布配置引用的来源

| 内容 | 来源和更新方式 |
| --- | --- |
| 海外 AI、国内 AI、Apple 智能 | 两端每 24 小时尝试直接刷新 MetaCubeX 三份完整分类。[海外 AI](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ai-!cn.yaml) · [国内 AI](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ai-cn.yaml) · [Apple 智能](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/apple-intelligence.yaml) |
| AI 补充 | 每日云端转换 Sukka 已维护的域名规则。Google 的共享验证路径由主机级规则覆盖。[上游清单](https://github.com/SukkaW/Surge/blob/master/Source/non_ip/ai.conf) |
| ChatGPT 语音 | 每日检查 OpenAI 官方地址，生成精确公网 IP 规则，处理纯 IP 连接。来源格式、地址范围或变化量超出规则时停止该次发布。[官方地址](https://openai.com/chatgpt-voice.json) |
| 登录、验证、连接器及共享主机 | 主配置补上已核对的专用与共享主机，例如 Google、微软和 Apple 登录，WorkOS、hCaptcha、Cloudflare 验证、Copilot、Firefly、Grammarly 与本项目使用的连接器。[ChatGPT](https://help.openai.com/en/articles/9247338-network-recommendations-for-chatgpt-errors-on-web-and-apps) · [Claude](https://code.claude.com/docs/en/network-config) · [GitHub Copilot](https://docs.github.com/en/copilot/reference/copilot-allowlist-reference) · [Apple](https://support.apple.com/en-us/101555) |

局域网例外保留优先。接下来先匹配 AI，再检查系统直连、广告、社交平台、国内分类与最终兜底。远程 AI 规则集尚未取到时，随本版主配置分发的域名和语音 IP 快照继续分流。更新规则集可获取新增条目，清除过期的内联后备需要刷新主配置。直订域名源的离线快照在维护者复核后更新。[快照与更新分工](../research/subscription-plan.json)

域名规则对同一主机上的全部路径生效。Google AI 搜索与普通搜索共用 `google.com`、`www.google.com`，Copilot 与普通 GitHub 使用 GitHub 主站，X 上的 Grok 与普通 X 使用 X 主站。这些已确认的共享主机均进 AI组。普通业务使用相同登录、支付、验证或 Apple 定位入口时也会共用该出口。[Google AI 搜索](https://support.google.com/websearch/answer/16011537) · [X 上的 Grok](https://help.x.com/en/using-x/about-grok)

<a id="stash-ai-dns-与地区报错2026-11-08"></a>

## 加密 DNS 与实际出口

两端为 AI 域名分类及明确主机配置 1.1.1.1、8.8.8.8 的加密 DNS，通过 AI组发起。机场节点自己的域名单独解析，避免连接代理时循环依赖。Stash iOS 3.6+ 使用 `follow-rule`，Clash 绑定具名代理组。语音 IP 规则使用 `no-resolve`。[Stash DNS](https://stash.wiki/features/dns-server) · [Mihomo DNS](https://wiki.metacubex.one/en/config/dns/)

1. 在设备刷新并应用**原主订阅**，核对文件头为 **ROUTE-20261210.2**，使用规则模式。保留私人机场，检查私人覆写是否覆盖分流、DNS 或策略组。
2. 等候规则集更新，重新打开 AI 应用并新建连接。旧的长连接可能继续使用原出口。
3. 在连接记录看业务域名、命中策略与最终节点。例如 ChatGPT 的 `ws.chatgpt.com`、Claude 的 `api.anthropic.com`、Gemini 的 `generativelanguage.googleapis.com` 应当收敛到同一 AI组。若发现香港或直连，先停止该账号会话，再核对规则模式、主配置版本、私人覆写和机场出口。

公开清单无法预知厂商新增的域名、定制企业网关或客户端自行绕过代理的流量。机场也可能依目标服务改变实际出口。名称白名单可限制选线，无法锁定机场此后提供的出口 IP、服务商地区判断或账号风控结果。
