# 淘宝、小红书、微博与天猫：当前专项范围

当前脚本版本 **AD-20261212.1**。在原 fmz200 接入范围内收紧广告判定，保护长数字和重复字段，详见[接入明细](FMZ-INTEGRATION.md)。旧版 `AD-20261020.4` 有部分手机脚本执行记录，本次只有离线测试，尚未确认手机上的广告效果。

| App | 当前已实现范围 | 仍未证明覆盖 |
|---|---|---|
| 淘宝 | 原专用splash响应中的展示字段/素材URL；新增带明确tao_splash场景的noah.query空JSON及advertisementservice.getadv广告接口 | 通用cloudvideo视频无法单凭接口名区分商品视频，poplayer可能是正常活动/领券，未整域/整接口封禁 |
| 微博 | 实时/预载开屏原生空JSON；4个专用SDK/素材主机；话题/搜索、热搜和评论的明确广告标记，保留 `commentAdType` 为 `"0"`、`"false"` 及未知值的普通项（4个精确API主机） | 首页friends_timeline全部信息流、国际版、所有备用链路 |
| 小红书 | 原开屏时间；启动配置splash；4个广告素材主机；edith/rec/www 的 v6 首页中 `ads_info` 带可识别广告 ID 的赞助项、www的ads/resource | 其他版本/私有结构；不改下载、水印、画质、用户信息，不删除普通带货/直播笔记 |
| 美团 | 原外卖loadInfo已知字段；v7 openscreen/startpicture；限定开屏GIF/JPG素材及同目录MP4空正文 | 美团主App所有启动链；不把MP4返回成空GIF，不拦正常领券/商品素材 |
| 京东 | 唯一查询functionId=start；二维/平铺已知广告展示控制与有效日期 | 只在POST正文或加密结构里的新接口/函数；保留原倒计时、订单和券 |
| 独立天猫 | 仍只有通用域名规则，未虚构专项 | 淘宝内共用接口不能代表独立天猫App已经适配 |

可沿用设备上已信任的自建 CA。主入口已整合上述专项、扩展域名规则和响应脚本，发布后刷新原 `config/stash.yaml` 即可。不要重复添加 App 广告覆写或 expanded。广告组 DIRECT 只控制域名拦截，HTTPS 脚本需通过 HTTP/MITM 暂停。

原淘宝、小红书和微博模块仅供追溯来源，日常无需另行导入。

```text
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/modules/ads/taobao.stoverride
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/modules/ads/xiaohongshu.stoverride
https://raw.githubusercontent.com/Panzm6111/Jimmy-s-Stash-rules/main/modules/ads/weibo.stoverride
```

主配置更新精确主机、脚本匹配条件和资源地址，脚本正文由 Stash 联网获取。远程脚本与广告规则集每 24 小时、机场节点每 6 小时尝试刷新。新增主机、处理条件或脚本版本参数时需刷新主配置，详见[更新教程](UPDATES.md)。MITM 解密范围是列出的整个主机，即使脚本只处理指定路径。不要解密银行或支付主域、安装他人 CA 或关闭 TLS 验证。

App 可在本地缓存预加载素材，即使没有新请求也可能显示广告。若日常遇到异常可查看[去广告排查说明](ADBLOCKING.md)，无需为此登录、清空数据或逐款测试。自动签到继续暂停。
