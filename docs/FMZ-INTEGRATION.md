# fmz200 去广告接入明细

当前广告脚本版本 **AD-20261215.1**，仍使用原 `config/stash.yaml`。无需新增覆写、换机场或重新安装证书。实际发布状态以 [PROGRESS](../PROGRESS.md) 为准。

以下接入记录来自 2026-10-20 审查的 [fmz200/wool_scripts](https://github.com/fmz200/wool_scripts) 固定提交 `5d5f63fcf98bc69d5f8f1b1bae6f86a01ee4bb97`，按 GPL-3.0 许可适配。本次仅收紧本项目的响应处理，未重新引入上游整包。

## 手机怎么更新

1. 发布后在 Stash 配置列表刷新原公共配置，确认文本开头含 `AD-20261215.1`。

   ```text
   https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/config/stash.yaml
   ```

2. 保留原私人机场覆写及自建证书，继续使用规则模式和已有选择。需要广告过滤时使用“广告拦截 → REJECT”，HTTPS 脚本依赖 HTTP/MITM。
3. 脚本地址包含 `?v=AD-20261215.1`，脚本正文由 Stash 联网加载。使用无更新地址的本地副本时，可从上述 URL 导入并关联已有私人覆写。
4. 需要排查时可打开[本机自检页](https://example.com/jimmy-stash-check)。页头显示自检脚本版本，各模块行显示对应响应脚本的执行版本。原生拒绝不写入响应计数。

不需要添加 fmz200 的 Quantumult X/Surge 链接，不需要另开 expanded。已有额外广告覆写应停用，避免与整合入口重复。

## 2026-12-12 的内容保护

需要重新序列化的响应脚本在回写前检查原始 JSON。微博时间线与知乎推荐流的新分支仅删除广告整行，直接保留其他值的原文。若含超出安全整数范围的数字、数字回写会改变原文（如长小数、`1.00`、`-0`）或同一对象有重复字段，整份原样放行。已开启本机诊断时显示 `unsafe-json`。含这类数据的广告也可能保留。对 204、205、206 响应不改写。微博、小红书和哔哩哔哩根据请求路径选择处理分支，忽略查询参数里出现的其他路径。

小红书首页与菜鸟分别要求 `ads_info` 或 `adItemDetail` 中有可识别的 `ad_id`、`adId` 或 `id`。微博热搜的 `promotion`、`promotion.ad` 及评论的 `commentAdType` 仅认 `true`、`1`、`"1"`、`"true"`、`"ad"`、`"广告"`，保留关闭标记和未知值。瑞幸只移除非空的 `data.ads` 数组，保留同层优惠券、积分等字段。贴吧只有在成功响应的 `data` 内仅有非空 `ad` 数组时才替换广告结果。

## 2026-10-20 接入范围与当前保留条件

以下源码行号均对应固定提交，不是会漂移的 main。完整 URL、SHA256 及协议变更模块清单见 [fmz-integration.json](../research/fmz-integration.json)。路径、正反例同时进入维护源和自动验证。

| App | 新增或补齐 | 来源与处理方式 | 业务边界 |
|---|---|---|---|
| 淘宝 | `acs.m.taobao.com/gw/mtop.alibaba.advertisementservice.getadv` | rewrite.snippet 第4427行，原生 `reject-dict`，限定API及可选数字版本段 | 不拦普通商品、搜索、订单、cloudvideo或poplayer；这是补充广告接口，不证明它是当前开屏主链 |
| 小红书 | `rec`、`www` 两个主机上的 `v6/homefeed`；`www` 的 `v*/ads/resource` | rewrite.snippet 第5521、5535行；xiaohongshu.js 第282–305行。首页只删除 `ads_info` 中含可识别广告 ID 的项；独立资源接口返回空JSON | 保留直播、带货笔记、下载、水印、画质、用户信息和推荐；不把未知v7结构当v6处理 |
| 微博 | `api/mapi.weibo.cn`、`api/mapi.weibo.com`；热搜 `page/flowpage`、评论 `mix_comments/container_detail_comment/container_detail_mix` | weibo.snippet 第95–118行；weibo_ads.js 第35–49、162–169行。仅过滤上述明确的推广与评论标记、完整的 `c_type:51` 或 `adType="广告"` | 不清整个页头、普通trend、地区内容、导航或会员状态。空/未知结构放行。首页全部时间线仍不声称覆盖 |
| 百度网盘（核对后不重复添加） | `issuecdn.baidupcs.com/issue/netdisk/guanggao` 素材目录 | rewrite.snippet 第883行；当时的域名扩展包已拒绝该主机 | 不额外MITM或挂载无效路径规则；网盘原ad/adx处理保留 |
| 网易云音乐 | 补齐 `interface1、2、4–9.music.163.com` 的 `api/ad`、`eapi/ad` | rewrite.snippet 第5188行；上游允许interface加一位数字。8个精确MITM主机及1条原生空JSON规则 | 原interface、interface3、ipv4保留；不通配任意主机，不拦播放、云贝、搜索。EAPI加密正文的兼容性仍待手机验证 |
| 知乎 | `commercial_api/answer或article/数字ID/bottom-v2` | rewrite.snippet 第6565行，原生空JSON | 仅商业广告接口，普通回答/文章正文不拦；不引入会员相关修改 |
| 美团 | `s3plus/flowplus.meituan.net/v*/目录/linglong/文件.mp4` | rewrite.snippet 第3180行。上游对该MP4使用reject-img，本项目改为原生reject-200空正文 | GIF/JPG继续用空图片；不给视频返回GIF。普通商品视频与goodsawardpic领券素材保留。空正文是否导致等待/重试须手机验收 |
| 已有fmz专项 | 根据已保存上游 `https?` 模式补齐 HTTP 匹配，包括淘宝、微博、小红书、美团及目录中相应模块 | 每个目录规则仍保留原来源摘录；HTTP正反例与原HTTPS路径一起验证 | 不扩大到所有URL，不修改仅有HTTPS依据的知乎等规则；没有证据认定此前缺HTTP就是开屏失败原因 |

当时原生动作由 38 条增至 43 条，精确 MITM 主机由 46 个增至 59 个（含自检主机）。本版为 49 条原生动作、12 份响应脚本和 1 份自检脚本，主机范围维持不变。MITM 解密涉及整个精确主机，广告处理只匹配指定路径。数量不能衡量效果。

## 之前已采用并继续保留

原40个App维护模块全部保留，当前完整路径及范围见 [AD-MODULES](AD-MODULES.md) 和 [AD-ARCHITECTURE](AD-ARCHITECTURE.md)：

- 淘宝专用splash的展示控制及带明确 `tao_splash` 场景的请求。
- 微博实时/预载开屏原生空JSON、专用SDK/素材域名、话题/搜索明确广告项。
- 小红书启动配置splash、广告时间、广告素材域名、edith的v6赞助项。
- 美团外卖loadInfo已知广告数组、openscreen/startpicture和限定图片；京东已知start响应。
- 高德、拼多多、联通、移动、知乎等已有经审查的广告路径；其他来源的B站、贴吧等不替换为未经审核的fmz整包。

主配置通过“基础广告”直接订阅 blackmatrix7 AdvertisingLite。仓库内快照仅作离线审查参考。未将 fmz200 的整份 `filter.list` 加到分流前面。

## 为什么没有把上游全部复制进来

| 上游部分 | 本次决定及具体原因 |
|---|---|
| 淘宝cloudvideo.video.query | 上游直接清通用视频资源、缓存及时间；缺少区分商品视频和开屏的样本，不整体启用。原splash中的广告视频URL仍会处理 |
| 淘宝poplayer JSON | 上游清整个活动素材并禁用，不能区分正常领券；不整体启用 |
| 小红书followfeed、搜索过滤、下载/画质/水印分支 | followfeed删推荐用户，不是已证实广告字段；搜索仅保留note可能删除普通搜索结果类型。下载等不属于本任务，完整正文日志和内容缓存也不引入 |
| 微博完整主脚本及详情净化 | 混合其他作者来源、皮肤/会员功能及广泛界面删除。本轮只提取fmz署名脚本中明确广告标记，保留导航和普通内容 |
| 瑞幸其他分支 | 上游还清商品推荐、兑换页响应，并匹配宽泛CDN图片。可能破坏正常点单/权益，保留原已审查adposNew，不扩大 |
| 京东其他functionId | 包含订单、物流、个人页服务和权益的精简，不能把界面精简当开屏修复；保留已知start处理 |
| 中国移动startInit、联通accountListData/getclientconfig | 混合启动和账号配置，整接口拒绝有业务风险；已有明确广告接口继续保留 |
| 美团goodsawardpic、waimai-alita ZIP、通用启动配置 | 无足够广告专用判据，不拦正常权益图或向ZIP返回JSON |
| 整份域名filter.list | 已阅读格式和相关App段落；包含业务/统计/关键词等多种规则，不能逐项证明适合当前白名单。现有域名扩展包保留，不将盲目叠加宣称为全面适配 |

以上是有选择的Stash适配，不是fmz全仓库的镜像或全功能承诺。没有加入会员解锁、自动签到、账号抓取或外部Cookie上传。

## 验证、更新与排查

离线测试使用模拟响应，检查广告与正常内容共存、错误和未知结构、长数字、重复字段、仅调用一次 `$done` 及诊断隐私。测试未使用真实账号或当前 App 响应，无法确认实际广告效果或故障原因。结果及发布记录见 [PROGRESS](../PROGRESS.md)。

无需专门登录或逐款反复测试。若日常遇到异常，可按[手机排查清单](PHONE-CHECKLIST.md)查看命中和固定状态。一次 `changed` 只表明脚本尝试回写，空记录也不能单独证明协议或证书有问题。

手机每 24 小时尝试刷新规则集和 JS。主配置按Stash配置页的托管订阅设置自动检查，首次迁移或需要立即取得修复时刷新原URL。兼容域名规则直接订阅上游，会随上游变化。需要转换的规则由 GitHub Actions 处理。**本页的HTTP/JS适配仍固定审查来源，修改后须验证并发布，不自动接入上游整包脚本。** 分工见[维护说明](MAINTENANCE.md)，不需要电脑每日运行。

日常无需保留历史订阅。怀疑误拦时，用“广告拦截 → DIRECT”单独排查域名规则，恢复原选择后再按需暂停 HTTP/MITM 排查改写。每次只改变一项，结束后恢复设置。详见[更新说明](UPDATES.md)。
