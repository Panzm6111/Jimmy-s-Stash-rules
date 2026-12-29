# 维护流程

核对[公共入口](../README.md)、四份配置页首与对应提交。设备加载和业务验收记录仅在本机保留。

## 找到维护源

| 改动 | 入口 | 同步范围 |
|---|---|---|
| 路由、DNS、故障处理 | [模板](../templates/) · [机场定义](../tools/airports.py) | NCloud、Cat 各自的 Stash 与 Clash |
| 节点及顺序 | [NCloud](../tools/curated_pools.py) · [Cat](../tools/cat_pools.py) | 按机场分别核对自动池、地区层级和手选 |
| 去广告 | [技术说明](AD-ARCHITECTURE.md) · [应用清单](APP-INVENTORY.md) · [来源与许可](SOURCES.md) | 两端域名层，另查 Stash 原生动作、脚本和证书范围 |
| 私人单链接 | 独立交付 | 单独核对现用模板、启动后备、脚本兼容、缓存和原地址 |

## 本地检查

先看分支、工作区、已有变更和本轮授权。Mac 使用项目虚拟环境和锁定的 Node。离线复核先用下列只读检查。设备测试、上游更新、私包构建、日更和发布需各自的授权。文档改动只核对受影响的内容。改生成逻辑时从维护源重建，发布前在不含私人材料的隔离副本验证。

```zsh
.venv/bin/python -B -X utf8 tools/check_rules.py
.venv/bin/python -B -X utf8 tools/render_ad_architecture.py
.venv/bin/python -B -X utf8 -m unittest discover -s tests -p "test_ncloud_report.py"
```

变更广告生成源后，在隔离位置用 `tools/build_ads.py` 重建，再用 `tools/validate.py` 对照。保留 Windows 设备专用脚本，勿在日常私有目录运行全仓发布测试。

[共同校验](../tools/check_rules.py)检查配置标记和 README、ROUTING、AI-COVERAGE、SUBSCRIBE 的版本。组名变化时用 [selection_compat.py](../tools/selection_compat.py) 离线比较成员，仅映射仍存在且唯一的选项，另查私人脚本。不要覆盖设备手选。

## 云端维护与发布

- [验证工作流](../.github/workflows/validate.yml)只读检查。新规则先核对来源、许可、格式和变化量，异常时停止发布。
- 客户端直接订阅兼容上游。另有 7 份规则需要转换，[日更工作流](../.github/workflows/refresh-rules.yml)计划北京时间 12:17 运行，可能延迟。查看最近一次成功运行和健康报告，无合格差异时不提交。
- 授权发版时逐项核对变更、远端基线、CI、主地址和依赖。私人订阅另验四个地址、未授权访问、加密缓存与部署范围。不要把私人构建放进公版日更。
- 最后检查[手机](PHONE-CHECKLIST.md)和[电脑](CLASH-VERGE.md#首次启用后检查规则集合)实际加载的配置、资源与业务表现。线上可下载、模拟通过、真机加载和使用效果分别记录。

[测量方式](NODE-STABILITY.md) · [协作约定](../AGENTS.md) · [更新周期](UPDATES.md)
