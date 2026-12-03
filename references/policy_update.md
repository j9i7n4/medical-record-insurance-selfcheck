# 动态政策联动与规则版本管理

## 目的

让每日官方源监测结果成为技能更新输入，而不是简单堆积新闻。每次病例自查都记录政策快照；新增高相关政策先生成变更卡，经人工审核和回归测试后再升级规则。

## 运行前

1. 读取本地知识库中的 `07-动态政策跟踪.md`，路径由 `--knowledge-base` 参数指定。
2. 计算文件SHA256，写入 `case_manifest.policy_snapshot`。
3. 使用 `scripts/policy_scan.py` 按病例关键词筛选候选条目。
4. 对候选政策核对原文：发布机关、文号、发布日期、生效日、适用地区、机构级别、是否设过渡期。

## 政策变更卡

```json
{
  "change_id": "PC-YYYYMMDD-001",
  "source_title": "",
  "issuer": "",
  "document_number": "",
  "publish_date": "",
  "effective_date": "",
  "applicable_region": "",
  "applicable_institution_level": "",
  "impacted_rule_ids": [],
  "old_rule": "",
  "new_rule": "",
  "case_scope": "PROSPECTIVE_OR_RETROACTIVE",
  "regression_cases": [],
  "review_status": "PENDING",
  "reviewer": "",
  "reviewed_at": ""
}
```

## 审核与发布

1. `PENDING`：只提示可能影响，不改变病例结论。
2. `APPROVED`：人工确认适用范围和口径。
3. `REJECTED`：记录不适用原因。
4. `PUBLISHED`：更新规则目录版本，保留旧版本和变更历史。

## 回归测试

至少覆盖：
- 旧口径下合规、新口径下疑似违规；
- 旧口径下疑似违规、新口径下合规；
- 生效日前服务不受新规影响；
- 非适用地区/机构不受影响；
- 材料缺失时不误判。

## 与每日自动化衔接

当前自动化为每日07:30监测S1–S10并写入07。技能只读取其结果，不自行修改自动化。发现高相关新增时，在病例报告“政策更新影响”节列出变更卡编号；规则升级由人工审核后执行。
