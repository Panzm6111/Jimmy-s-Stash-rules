# Stash 能力、证据等级与版本门槛

历史能力核对始于 2026-10-20。2026-12-12 按仓库当前配置更新实现说明。iPhone Stash 的实机表现仍未验收。

2026-12-12 复核了 [HTTP 改写](https://stash.wiki/en/http-engine/rewrite)、[请求和响应脚本](https://stash.wiki/en/script/rewrite-requests) 与[策略组](https://stash.wiki/proxy-protocols/proxy-groups)的现行文档。下方 403 为历史访问记录，无法据此推断设备版本和实际拦截效果。

## 2026-10-28远程更新核对

已实际取得[规则集合](https://stash.wiki/rules/rule-set)、[脚本管理](https://stash.wiki/en/script/manage-script)及[服务提供商订阅](https://stash.wiki/features/service-provider-subscription)正文。URL规则集与脚本支持interval，托管主配置的首行#SUBSCRIBED默认每12小时检查。这次只确认这些更新能力，不替代iPhone实际运行、界面保留行为、HTTP最低版本或广告效果验收。

## 历史访问阻塞（2026-10-20）

**当时云网络策略拒绝访问 Stash 官方文档站 [stash.wiki](https://stash.wiki/)**：HTTPS CONNECT 返回 403，页面内容未下载。所保存的域名放行草稿尚未应用到本机（运行配置 revision=1，custom allowed_hosts 为空）。这不是 Stash 网站返回的业务错误，也不是已获官方支持的证明。

当时 HTTP 文档请求返回 403，项目依据用户提供的官方调查采用 `http.url-rewrite` 和原生空响应动作。旧 `rewrite` 别名是否仍兼容未知。旧版 `AD-20261020.3` 恢复 URL 声明后用户确认可以导入，但开屏广告仍在。此后增加手动自检。

历史反馈已确认规则模式、广告组 REJECT、HTTP/MITM 开启及设备信任自建证书。当时未能确定所有开屏异常的共同原因。本次响应保护使用模拟数据测试。遇到问题时可按[手机排查清单](PHONE-CHECKLIST.md)查看，日常无需逐款测试。

## 已有来源与仍需确认的能力

| 能力 | 本项目采用的方式与证据 | 官方来源/版本要求状态 |
|---|---|---|
| 主配置 | `config/stash.yaml` 为当前统一整合入口；`templates/stash-main.yaml` 仅保留作生成维护模板，不是发布入口。不放真实 URL，不假设任意 YAML 环境变量展开 | 官方入口 https://stash.wiki/；下载/编辑/更新行为仍待读取当前正文；不编造最低版本 |
| 覆写与深层映射 | 整合主配置 + 仅设备保存的私人 provider URL覆写；广告模块保留为构建源，有app2smile原生Stash源码参考 | 原生参考 `module/bilibili.stoverride`、`module/tieba.stoverride` 在锁定版本中实际存在。真实 map/list/rules 合并与覆写顺序需官方文档和合并预览复核 |
| 代理集 | `proxy-providers`，固定名称“机场”，更新间隔 21600 秒；真实订阅仅设备填写 | `proxies:` 节点文件为本项目明确采用的目标结构；全配置/Base64/URI/不同 VLESS 传输的原生支持不能在本云机断言；须看当前官方代理集/协议文档 |
| 软件选择地区池 | 常规业务组保留地区及手动选择。已识别的 AI 请求和专用加密 DNS 使用同一“AI组”，默认选 NCloud 的 AI Top12 或 Cat 的 AI Top7，应急可手动改选含香港的自动节点 | 分组及优先级见[分流说明](ROUTING.md)。Stash 的真实空池、全失效和恢复行为待实机确认 |
| 自动测速 | “AI组”外层使用 `select`。Top 以 `fallback` 按美国、欧洲、亚洲的顺序使用隐藏测速组。Cat 欧洲逐条回退，亚洲仅日本。组内每 3 秒检查 ChatGPT 入口，容差 200 ms。具体声明见[公共配置](../config/stash.yaml) | [历史原生示例](https://github.com/jinzaizhichi/stash-example/blob/c0f273b8539b0aa648e0cab90cae7e5b4922a098/config.yaml#L434) 仅作字段参考。测速不能判断账号地区、服务登录或真实会话是否连续 |
| 规则集 | 按资源格式直订上游或使用转换后的规则，设置每 24 小时尝试刷新 | 核对下载与解析结果后，实际设备是否加载成功仍需看 Stash 的资源状态 |
| MITM | 仅 `http.mitm` 中的精确域名，设备生成证书，不含 CA 私钥 | app2smile Stash 原生覆写直接使用 `http.mitm`；当前证书菜单与最低版本待官方和设备确认；不设置泛域名或关闭 TLS 校验 |
| HTTP原生URL重写 | `http.url-rewrite`；保留reject/reject-200/reject-dict/reject-img语义，校验器也接受reject-array | 依据用户此前提供的当前官方文档调查。旧blackmatrix7原生文件使用rewrite，别名兼容仍未证实；当前官文正文下载失败，最低Stash版本未知。用户将全部更新到最新版；没有编造版本号 |
| 响应脚本 | `http.script` + `script-providers`；response、require-body:true、timeout:5；默认无控制台日志。自检页手动开启15分钟固定状态记录 | app2smile原生覆写、blackmatrix7锁定`AdvertisingScript.stoverride`中的argument声明已实际读取并哈希锁定；不是当前官方或手机执行证明。没有证据时不盲改`$response.status`、method、body类型保护；自动长度/压缩处理需真机验收 |
| 固定空响应与Mock | 已移除原共享请求JS；原生URL动作直接处理固定空结果。需要先识别真实成功结构的业务仍用响应JS | 用户提供当前官方列出五种reject和Mock；当前固定结果不需自定义Mock。没有把普通拒绝与合法无广告结果视为相同，没有声称验证了原生返回字节/头部 |
| 整合专项与恢复 | 统一入口内置40个原专项，用户已取消逐App开关要求；域名拦截用广告组控制，HTTP处理通过HTTP/MITM设置暂停 | 入口结构符合新需求，真实效果仍待手机验收。旧分层文件只保留兼容；关闭额外同名覆写不能撤销内置动作，不可混装 |
| 临时诊断探针 | 仅已审阅58个App精确主机的request handler，require-body:false；只记录URL是否命中预期，不改请求 | 字段形态有既有原生request参考；诊断覆写默认关闭，应与正式App专项隔离对照。没日志不能单独证明没进MITM |
| 手动自检页与本机临时记录 | 整合入口增加example.com精确MITM及单独路径request handler，`$done({response:{status,headers,body}})`返回本机页面。`$persistentStore.read/write`仅存15分钟内的固定状态、计数和时间 | 已核对NobyDa锁定原生Stash IPA-Installer模块及其JS：request响应包装和read/write调用均存在；仅作API用法依据，不复制安装器业务。来源哈希见[SOURCES](SOURCES.md)。没有新增真机成功结论；HTTPS页只证明测试主机的执行，不证明App命中 |
| HTTP/3 | 按既有调查，HTTP/3 可能绕过现有改写处理 | 当前无真实 QUIC 证据。未添加全局 UDP 阻断，也不根据主机名猜测传输协议 |
| 整合入口的脚本来源 | `script-providers.<name>.url` 指向本仓库原JS文件，`interval: 86400`；不再生成仅含content的provider | 用户实机报`provider: url,payload, path are all empty`；出错的旧配置中11个content-only脚本声明没有这些来源字段。恢复项目既有app2smile原生Stash覆写使用的URL写法；不据报错猜测payload正文类型或最低版本 |
| 脚本更新 | 整合主入口通过 `?v=AD-20261215.1` 区分资源请求。新增主机、匹配条件或版本参数时需刷新主配置 | 版本参数不能固定提交。Stash 实际缓存和刷新时机未做手机测试 |
| 响应内容保护 | 所有响应脚本在回写前检查不安全数字和重复字段。保护触发时保留原文，手动诊断中显示 `unsafe-json` | [离线回归](../tests/ads.test.cjs) 使用合成数据，未采集私人响应。具体保护与可能漏拦的情况见[接入明细](FMZ-INTEGRATION.md) |
| 策略选择保留 | 固定配置名称、策略组名、provider 名；不写未经核实的 profile.store-selected | native 持久化行为未验证。普通 YAML 合并不能保存 UI 的运行时选择；更新前记下选择，更新后核对，必要时重选 |
| 定时签到（已暂停，仅备忘） | **不生成 cron**，用户已暂停此项 | 官方当前 cron 字段、时区、前后台语义、错过补跑及最低版本尚未查实；不能把 Surge cron 原样复制，也不承诺后台准点 |
| 原生持久化/通知（签到备忘） | 日后用户明确恢复才继续，不作为当前交付前提 | N 携程脚本源码列出 Stash，但兼容声明不是本项目实机证明；当前未创建凭据存储脚本 |

## 必须复核的官方文档项目

从官方首页进入：配置/覆写、代理集与节点协议、策略组、规则集、HTTP/MITM、JavaScript API、版本更新记录（定时任务只作未来签到备忘）。记录每页最终 URL、获取日期、适用 Stash 版本和关键原文摘要。尚未成功读取的页面不伪造深层链接。

特别核实：

1. 多覆写的规则是前插还是覆盖，http.script 与 http.mitm 是否合并；不同版本 UI 的排序如何对应优先级。
2. `filter` 是否同时作用于静态 proxies 和 use；`url-test` 对REJECT、静态节点与provider的测试处理、缓存、空集与全部失败行为。拒绝连接不能被视作“成功且0毫秒”的最快节点。若设备表现不符，必须先修配置；不能暗中允许DIRECT或其他地区。
3. 订阅解析格式、VLESS/Reality/XTLS/WS/gRPC 等逐项支持。不能把一个基础 VLESS 示例推广为支持所有机场 VLESS。
4. provider 更新失败/节点改名对缓存和选择的处理；软件组选择的持久化边界。
5. 自动签到已暂停，cron及账号凭据存储留待用户以后明确恢复时重新调查；当前仅使用无凭据的诊断状态存储，不实现签到。

[research/projects.json](../research/projects.json) 与 [sources.lock.json](../research/sources.lock.json) 可以复查已读原生模块和脚本，而不是用另一个代理客户端代替 Stash。

现行分流版本为 `ROUTE-20261219.2`，手机补充为 `MOBILE-AD-20261102.1`，HTTP/JS 为 `AD-20261215.1`。规则集与脚本每 24 小时、机场每 6 小时尝试刷新，主配置按托管订阅设置更新。测速、订阅更新和脚本更新各自独立。详见[更新说明](UPDATES.md)和[广告技术规格](AD-ARCHITECTURE.md)。自动签到继续暂停。
