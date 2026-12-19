# 当前维护流程

[NCloud Rules 与 Cat Rules](../README.md) 各有一份 Stash 和一份 Clash 主订阅。两版同一客户端的分流、DNS、规则集、广告策略必须保持一致。只按机场分开维护线路和节点选择。旧版 Windows 规则发布任务已停用，不重新安装。另行授权的 [NCloud 本机监测](NODE-STABILITY.md)仅做测量和报告，不发布规则。

## 自动执行

Stash 29份、Clash 28份兼容规则由客户端直接订阅上游，24小时尝试刷新（合计30个不同地址）。7份必要转换由[必要规则云端更新](../.github/workflows/refresh-rules.yml)每天北京时间12:17计划执行，也可在Actions页面手动运行。GitHub调度可能延迟，长期无活动可能停用，不能承诺准点。

云端只检查核准来源、许可、语法与变化量，生成并运行回归后精确提交。未知格式、许可变化、大差量或验证失败停止发布；没有实际变化不提交。私人机场和节点不进入这个流程。普通后续维护仍使用正常Git提交，不对每日任务启用强制推送。

每天还运行`tools/verify_subscriptions.py`，读取30个直订上游地址，检查HTTP、格式、空集及相对已审查快照的变化量，并使用本次真实下载内容检查两端的代表性域名、AI 分类和语音地址。移除超过10%、总变化超过25%或超过5000条，沿用现有差量门槛进入人工审查；该门槛是报警条件，不证明上游维护差。基线只在人工审查后更新，不自动接受异常。公开主配置推送时的CI也执行同样检查。

无变化也会产生带UTC检查时间的Actions Summary和`public-subscription-health`附件，保存30天；只上传两份明确指定的公开健康报告，不上传整个.local、原始节点或私人URL。不为时间戳制造Git提交。失败使工作流失败并停止本轮转换发布；客户端仍直订上游，此监测不能冻结或回滚设备已下载的规则。

通知使用GitHub Actions原生失败通知，是否收邮件/站内通知取决于账号的Actions通知设置，仓库代码无法替用户保证开启。到GitHub Settings → Notifications → Actions确认接收失败工作流通知。计划未启动时无法依靠同一个计划自报故障；查最近一次成功运行时间，而不是最后一次规则提交时间。未额外建立电脑任务或外部告警服务。

## 两条工作流共用的检查

[验证工作流](../.github/workflows/validate.yml)用只读权限，先跑 `tools/check_rules.py --phase before`，中间单独检查 Clash 构建，再跑 `--phase after`。[更新工作流](../.github/workflows/refresh-rules.yml)在更新步骤后一次跑完相同的离线检查。只有更新作业有仓库写权限。在线上游核查、结果归档及发布留在各自的工作流中。

本机用 `.\.venv\Scripts\python.exe -B -X utf8 tools/check_rules.py` 可单独重现这九组测试和项目校验。它不刷新订阅、不发布，也不包含下方全库测试。新增公共规则检查只维护[共用脚本](../tools/check_rules.py)，顺序和权限分开核对。

### 每次发布核对

两条工作流在离线校验阶段核对四份配置的路由版本、从 YAML 重算的配置标记和四个使用入口的版本。每次发布前检查远端 main 与本地基线、暂存清单、生成器重建结果和隔离副本测试。工作流和它调用的新脚本须在同一版中交付。发布后核对远端提交、该提交的 CI、原主订阅与固定提交地址及其仓内依赖的文件哈希。客户端实载与业务表现分开验收。

## 项目开发

维护源、模块、规则快照、许可证和测试是生成当前四个入口所需内容，不是旧发布版本。选线维护源为 [NCloud](../tools/curated_pools.py)、[Cat](../tools/cat_pools.py) 和共用模板。运行构建后按下列命令复核。

```text
python -X utf8 tools/build_ads.py
python -X utf8 -m unittest discover -s tests -p "test_*.py" -v
python -X utf8 tools/validate.py
```

Windows使用项目`.venv`内的Python并启用UTF-8；JS验证还需要Node。全库检查应在仅含受控文件的隔离副本执行，避免读取`.local`内的私人备份。上游专项HTTP/JS和Adobe官方补充仍需人工审查，不盲目整包覆盖。

保留`PROGRESS.md`为唯一状态主文件，每次重要变更原位记录证据和未验收边界。需求和沟通过程、历史研究数据继续保存；源码删减前先核对实际生成/导入依赖。详情见[协作入口](../AGENTS.md)、[来源](SOURCES.md)和[更新说明](UPDATES.md)。

## 本次历史整理

2026-11-02用户明确要求删除旧版本并清空Git提交历史，只留整理后的新起点。整理前公开main已在本机`.local/cleanup-20261102/`备份并校验，备份不上传。GitHub保留main与两份最新入口；历史文档中的旧路径、提交号和旧教程只作为过程记录，不再是当前下载入口。
