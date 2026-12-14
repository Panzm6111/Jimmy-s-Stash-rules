# 来源、许可证与维护

## 2026-12-15 的新增来源

[网络校时](https://github.com/MetaCubeX/meta-rules-dat/blob/meta/geo/geosite/category-ntp.yaml)按整份域名列表直订，初次审核 113 条。固定提交、哈希和 GPL-3.0 许可见[社区来源](../research/community-sources.json)。[知乎推荐流参考](https://github.com/app2smile/rules/blob/df6366a7024e0b3f0aa3510c5b791eea6f3cba89/js/zhihu.js)沿用[MIT 许可](../licenses/app2smile-MIT.txt)，仅适配 feed_advert，移除日志、通知及视频 ID 处理。微博继续沿用 fmz200 的 GPL-3.0 版本，新增列表处理为本地实现。

[广告复核](../research/ad-routing-review.json)列出对照库、文件摘要与按主机核实的决定。外部规则仅作交叉检查，未引入完整追踪拦截库或运行第三方远程脚本。精确主机由现有模块和审核表共同生成，普通规则的云端转换不自动扩充这张表。

核实日期 2026-10-20。未运行第三方签到代码；已读取的文件、完整 Git SHA、内容 SHA256 与仓库最新提交时间分别见 [projects.json](../research/projects.json) 和 [sources.lock.json](../research/sources.lock.json)。仓库有新提交不证明每个旧脚本仍然有效。

2026-11-02新增秋风纯广告整集，固定提交`72dd30fb6d5e2ff7b5bcdbecf164d288f41d9dfa`，来源/输入输出哈希见[community-sources.json](../research/community-sources.json)，[GPL-3.0许可证](../licenses/AWAvenue-GPL-3.0.txt)。运行时直订Only.Ads域名YAML，完整保留精确/后缀语义，只用于Stash最低优先级手机补充；原HTTP/JS不变。

## 实际复用内容

| 来源 | 许可 | 本项目使用 | 维护/兼容证据 |
|---|---|---|---|
| [blackmatrix7/ios_rule_script](https://github.com/blackmatrix7/ios_rule_script) @ `7dd06b44f5093dd5404e1e5f3bca5452d97146ef` | GPL-2.0，原文 [licenses/blackmatrix7-GPL-2.0.txt](../licenses/blackmatrix7-GPL-2.0.txt) | Netflix、YouTube、Telegram、China 和 AdvertisingLite 数据。只转为 native 基本 classical 规则，不导入 Clash 配置/内核专用功能 | 仓库最后提交 2026-10-18 北京时间；各数据文件头的更新时间更早。全量读取后发现部分同名 `.yaml` 是拆分片段，优先使用 Classical；去掉 PROCESS-NAME/IP-ASN 等未核实项；精确遗漏列表在 lock 中 |
| [app2smile/rules](https://github.com/app2smile/rules) @ `df6366a7024e0b3f0aa3510c5b791eea6f3cba89` | MIT，原文 [licenses/app2smile-MIT.txt](../licenses/app2smile-MIT.txt) | 修改 `bilibili-json.js` 和 `tieba-json.js` 的明确广告处理；保留归属，自己保存无外联的缩小脚本 | 实际存在 `module/bilibili.stoverride`、`module/tieba.stoverride` 原生配置，含 HTTP/MITM/script-providers 字段。仓库提交 2026-03-04，不等于 JSON 处理在当前 App 实测有效 |
| [v2fly/domain-list-community](https://github.com/v2fly/domain-list-community) @ `6ee52f2c36634aeabeb9c4ba486ca02cd84c3d4f` | MIT，原文 [licenses/v2fly-domain-list-community-MIT.txt](../licenses/v2fly-domain-list-community-MIT.txt) | 历史人工精选方案，2026-10-29已退出生成链；当前完整维护集见[社区来源](COMMUNITY-SOURCES.md) | 提交日期2026-10-19；实际文件及许可证已读取，SHA256、所选/剔除项见[AI来源清单](../research/ai-sources.json)。不直接导入其整套配置或把 `!cn` 分类视为非中国厂商证明；123条规则、25类服务均未做账号解锁实测 |
| 项目原创配置、教程、验证工具 | [MIT](../LICENSE) | 稳定路径、整合入口与设备私人覆写、较窄的Apple/Microsoft域名表、测试与工具 | 普通 YAML/脚本模型通过不等于 Stash 内核验收；完整能力限制另列 |

上游原始规则以公开源码形式可取得；锁文件记录每个来源路径及 SHA，刷新脚本就是本项目转换流程。修改后的广告脚本保留 MIT 归属与修改说明。第三方数据仍保持其原许可，不用根 MIT 重新授权。没有复制未明确授权的广告/签到包。

本项目把规则数据复用与配置兼容分开：读取某目录名为 Clash 的**规则数据**，转换为可审计的基本规则类型，不等于套用 Clash Meta 配置。没有执行 Mihomo/Surge/QX 来冒充 Stash 验证。

## 更新策略

兼容规则由客户端直接订阅维护中的上游，86400秒尝试刷新；Stash 29份、Clash 28份。7份必要转换由GitHub每天北京时间12:17计划执行，有实际变化且验证通过才发布，另检查30个直订URL和两端代表性路由。旧电脑任务已移除，不需日常开机维护。

HTTP/JS、MITM和许可变化仍须审查，远程JS读取本仓库发布版本，不直接执行上游未知代码。开启主配置自动更新，结构变更发布后立即刷新；iOS后台/断网时不保证准点。手动维护工具仅供需要时审查，统一机制见[更新说明](UPDATES.md)。以下命令保留供维护者审查指定提交：

```sh
# 将 FULL_REVIEWED_COMMIT 换成已审查的上游完整 40 位 commit：
python tools/refresh_rules.py --revision FULL_REVIEWED_COMMIT
# 预览通过并审核差异后才加 --write：
python tools/refresh_rules.py --revision FULL_REVIEWED_COMMIT --write
python tools/build_ads.py --write
python tools/validate.py
python tools/audit_remote.py upstream
```

TLS 与已有源内容校验保持开启。刷新同一 SHA 必须匹配原校验值；新 SHA 的许可变化必须先人工审查，不能关闭 TLS 或改预期 checksum 让不匹配的数据通过。刷新只改公共快照/锁文件及其生成结果，不接触私人设备配置。最新实际采用的普通规则提交和文件哈希以 `research/sources.lock.json` 为准；本页历史审查日期不代表后来自动检查了广告效果。发布时在 PROGRESS 记录变更及验证范围。

广告脚本不自动拉取上游最新源码：上游广泛修改和日志可能影响隐私/正常功能，须重新阅读代码、更新归属和测试后再替换本项目原路径。

海外AI采用完整维护集，来源、许可、精确版本和离线参考记录于`research/community-sources.json`与`research/subscription-plan.json`。维护源转换使用`tools/community_rules.py`；客户端直订兼容主集，Sukka补充由云端转换，不再使用旧精选域名命令。范围与共享登录边界见[AI-COVERAGE](AI-COVERAGE.md)。

## 调查但未复用

24 平台的项目、许可、维护、实际代码和适配判断详见 [签到调查](CHECKIN-RESEARCH.md)。其中没有许可证的项目只用于发现实现线索，不复制脚本；Android Auto.js 不能当 Stash JS；Python/Node.js 需明确改写不能直接导入。外部签名/推送服务、抽奖/分享/购买/兑换等均不作为默认功能。

## 官方来源

Stash 官方文档入口：https://stash.wiki/ 。历史HTTP能力调查曾受云网络 CONNECT 403 阻塞；2026-11-02已复核[托管订阅定时更新说明](https://stash.wiki/features/service-provider-subscription)，其默认12小时间隔可在配置页调整。该页核对不代表其他原生能力或最低版本均已确认。已有原生公开模块仅作为辅助证据，具体未核实清单见 [STASH-CAPABILITIES.md](STASH-CAPABILITIES.md)。

## 广告来源与修改（.4修订记录；当前增量见下方.5）

| 来源与固定版本 | 许可、实际读取与取用 | 当前边界 |
|---|---|---|
| [fmz200/wool_scripts](https://github.com/fmz200/wool_scripts) @ `5d5f63fcf98bc69d5f8f1b1bae6f86a01ee4bb97` | [GPL-3.0-only原文](../licenses/fmz200-GPL-3.0.txt)；`rewrite.snippet`、`weibo.snippet`、`myBlockAds.js`、小红书、阿里云盘、菜鸟、京东、微博JS已读；当前源文件日期与行号/哈希在[修复证据](../research/ad-repair-evidence.json) | 手工审查并适配，不整包导入QX。补充明确广告端点/字段/素材；没有复制微博第三方launch整包或小红书水印/下载/画质/用户改写/完整正文日志 |
| blackmatrix7/ios_rule_script，版本见上表 | GPL-2.0；京东/美团仅提取启动已知字段；旧原生Advertising文件只作历史格式参考，另读AdvertisingScript中的`argument`声明并锁定哈希 | 当前改用用户提供官方调查中的url-rewrite；不把历史rewrite证明成当前别名。京东fmz平铺结构只作事实线索，未把其整包GPL3代码混入GPL2脚本 |
| [NobyDa/Script](https://github.com/NobyDa/Script) @ `0b8d083d444f4476700cb9d5d059c07b42da85eb` | [GPL-3.0-only原文](../licenses/NobyDa-GPL-3.0.txt)；公众号getappmsgad广告数组与数量分支，保留appid | 仅文章广告，不含聊天/朋友圈/视频号。原生IPA-Installer模块与JS另作request响应和持久化API参考，不复制/运行安装器功能 |
| app2smile/rules，版本见上表 | MIT；B站/贴吧原分支继续保留，使用本项目共同运行保护模板 | B站protobuf未实现；不因存在Stash模块便认定当前广告全部有效 |
| 项目原创运行模板、诊断工具 | MIT原创部分；派生运行JS仍按各自MIT/GPL2/GPL3归属，完整可读转换源在`tools/ad_transforms` | 11个响应JS各自独立构建；手动自检页在同一入口，旧只读probe默认不挂载。仅手动开始后的15分钟内写本机固定诊断状态，不捕获Cookie、不外联、不写账号数据 |

基础38条与扩展38,066条仍来自同一固定AdvertisingLite Classical快照，不增加数量冒充效果。在AD-20261020.2时，按用户要求把原主入口恢复为整合订阅，纳入全部40款已有专项和11份响应JS。当时的AD-20261020.4由同一入口声明脚本URL及手动自检，广告RULE-SET默认引用扩展快照；局域网、关键系统服务与私人精确白名单优先。旧main.yaml＋core保留38条基础包及expanded兼容机制；当前用户无需导入这些文件。扩展接入另加flowplus.meituan.net与bootpreload.uve.weibo.com精确DIRECT例外，避免上游整域拒绝与已审阅路径处理竞争；未改上游规则快照，实际原生顺序仍待设备确认。逐App开关需求已取消，整合入口无需另开expanded或App覆写；来源内容与处理范围未因此增加，具体见[模块目录](AD-MODULES.md)。

2026-10-20已有HEAD核对记录：fmz200和app2smile仍等于所用固定提交；blackmatrix7推进至`f9e403a75bbc4bee939c6d8dd766cf78f1b512f3`，但采用的startup.js、AdvertisingScript原生声明、AdvertisingLite Classical三个文件与固定版本逐字相同，保留原已审查快照。维护状态证据在ad-repair-evidence.json。

已有来源审计记录为45/45个锁定公开来源HTTP200且哈希一致（含未改动AI来源）；这只证明这些文件可获取和版本一致，不证明上游每个旧接口仍有效。没有请求真实账号业务接口，没有保存私人订阅响应或生产抓包。上游提交日期/文件头日期都不等于最新版App测试成功。当前独立官方正文复核仍被网络403阻断，最小版本未编造；用户提供的当前官方调查与本地证据明确分开记录。

原固定空JSON/空正文的共享request脚本已删除，微博两条开屏也用原生reject-dict，联通两条恢复reject-img；不再把QX动作未经核实挪入旧rewrite字段。Mock评估后当前不需要：已有原生固定空结果可表达，条件性响应处理仍保留JS。原生字段采用用户提供的当前官方能力清单，手机返回类型/业务回退仍需验收。

AD-20261020.2曾在整合入口和本地包使用`script-providers.content`；用户随后反馈`provider: url,payload, path are all empty`，11个仅含content的脚本声明与该缺失字段条件直接对应。AD-20261020.3恢复`url`与`interval`声明，沿用项目既有原生Stash来源与原脚本地址，脚本逻辑及各自许可证不变。历史content示例已停止维护，不能继续作为当前兼容性的依据；本次不猜测payload类型或最低版本，也不把离线验证当手机导入通过。probe仍默认关闭。当时ZIP保留原路径、来源与源码，但脚本仍需联网取得；旧离线包现已退役，不把其中的广告覆写叠加到当前整合入口。

用户随后确认`.3`导入可用，但开屏仍在；规则模式、广告组REJECT、HTTP/MITM与证书信任已确认。`.4`保留原38条原生动作和11份广告转换逻辑，新增自检页和响应脚本的临时固定状态记录。当前无真实响应样本，不能将模拟宿主对象形态或缺少记录认定为根因；也没有因缺少证据盲目放宽业务结构保护。

自检API依据为同一NobyDa固定提交中的[`Stash/IPA-Installer.stoverride`](https://github.com/NobyDa/Script/blob/0b8d083d444f4476700cb9d5d059c07b42da85eb/Stash/IPA-Installer.stoverride)及其引用的[`IPA-Installer/IPA-Installer.js`](https://github.com/NobyDa/Script/blob/0b8d083d444f4476700cb9d5d059c07b42da85eb/IPA-Installer/IPA-Installer.js)。JS本次读取SHA256为`c7b2887cafcbe563f022488e04a7fafed9160465fc939f5d0cfa048232216499`，与既有锁记录一致：L70/L76示例返回`{response:{status,headers,body}}`；L112/L116使用`$persistentStore.read(key)`、`write(value,key)`；L142–146仅对另一宿主展开response，Stash保留包装交给`$done`。本项目仅参考API约定，自己编写诊断页面与固定状态存储，不复制安装业务，不运行下载的安装器。该证据不替代当前官方最低版本或本项目iPhone执行验收。

自检新增精确`example.com`解密主机，request脚本只处理`/jimmy-stash-check`；其余45个App主机不扩大。所有页面内容在本机生成，不访问外部统计或上传接口。开始后仅保存模块版本、时间、固定状态计数，15分钟后停止新增记录；默认未开始无写入或日志。12个主入口脚本URL加`?v=AD-20261020.4`以区分新资源请求，文件路径保持不变；这个参数不是不可变版本快照，原生缓存更新仍需手机确认。

调查但未复用：[Maasea/sgmodule](https://github.com/Maasea/sgmodule) @ `65075cdb388fc5e3094afd7e7314c67b243f3525`（Apache-2.0）的YouTube方案含二进制、请求/响应配套及其他功能，当前没有复制。Spotify等修改会员权限的方案不纳入。`Muldec/stash-wiki`实际是另一媒体库产品，不作为iPhone Stash官方资料。没有许可、混淆且未审清或影响正常权益的代码不盲目复制。

## 广告构建与证据同步

`research/ad-catalog.json`是35个生成模块的源数据；原5款模块在原路径维护。`tools/ad_transforms`保存12份有归属的广告转换源，`build_ad_scripts.py`生成同名稳定JS并引入原创观察记录逻辑；`build_ad_diagnostics.py`生成手动自检页、对应模块和旧只读probe。`build_subscription.py`构建原公共入口，`config_helpers.py`提供当前生成链共用的序列化和规则展开函数，不再构建旧离线包。详细规格的真实声明/完整JS附录由`render_ad_architecture.py`生成，避免文档再次保留旧代码。

维护者修改功能后执行`python -X utf8 tools/build_ads.py --write`重建，再运行`python tools/validate.py`及私人配置回归。纯文字调整仍须检查生成一致性、链接和运行结构未变，不把重复运行功能测试当作新的手机证据。输出哈希由构建同步，**不改变上游固定SHA或源哈希**；升级来源仍须先审查许可、实际代码与业务影响。不能为通过审计修改源校验值或关闭TLS。真实手机验收单独记录，当前均未完成。

## fmz200指定来源接入 AD-20261020.5

2026-10-20重新拉取fmz200完整公开仓库并审查实际源码，HEAD仍为`5d5f63fcf98bc69d5f8f1b1bae6f86a01ee4bb97`，不是新的上游版本。GPL-3.0许可证文本与已保存文件一致。新增范围、原文件及行号、正常业务保护与未采用内容见[接入明细](FMZ-INTEGRATION.md)；10份审阅文件的固定URL和SHA256见[审计JSON](../research/fmz-integration.json)。不直接加载Quantumult X或Surge整包；保留源许可和署名，公开改写源码。

当时新增5条原生动作（合计43条），补齐小红书/微博主机和微博广告分支，以及有来源依据的HTTP匹配。当前58个App精确MITM主机加自检example.com，共59个；解密覆盖整个精确主机，实际修改限于所列路径。规则和脚本由本仓库生成发布，手机不直接加载fmz200 main。上游变化仍由现有maintain.py报告后审阅适配；不会自动执行未审查上游脚本。
