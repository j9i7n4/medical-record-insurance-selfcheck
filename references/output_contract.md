# 输出契约

## 1. 病例清单 `case_manifest.json`

必填：
- `case_id`：脱敏病例号。
- `created_at`：运行时间。
- `hospital_level`：机构级别。
- `region`：适用地区。
- `service_period`：服务日期范围。
- `policy_snapshot`：动态政策快照日期与SHA256。
- `files`：文件数组。

每个文件：
- `source_id`、`original_name`、`format`、`size_bytes`、`sha256`；
- `record_type`：首次病程/出院记录/结算清单/医嘱单/住院志/日常病程/护理/知情同意/收费明细/其他；
- `extraction_status`：`EXTRACTED`、`PARTIAL`、`UNREADABLE`、`NOT_PROCESSED`；
- `coverage`：页数、已读页、不可读页、工作表、行范围；
- `privacy_action`：脱敏动作。

## 2. 证据单元 `evidence_units.json`

每个证据单元：
- `evidence_id`：E001起，唯一。
- `source_id`：对应文件。
- `location`：PDF页码、Word段落/表格、Excel工作表+单元格、图片区域、文本行号。
- `record_type`、`event_time`、`actor`。
- `verbatim_excerpt`：最小必要原文，不含直接标识。
- `normalized_fact`：归一化事实。
- `extraction_method`：TEXT/PDF_TEXT/VISUAL_OCR/SHEET/JSON。
- `confidence`：HIGH/MEDIUM/LOW。
- `notes`：识读不清、缺上下文等。

## 3. 发现项 `findings.json`

每个发现项必填：
- `finding_id`：F001起。
- `case_id`。
- `track`：`MEDICAL_RECORD_DEFECT`或`INSURANCE_SUSPECTED_RISK`。
- `rule_id`、`rule_version`。
- `category`：时限/签名/修改/一致性/真实性/合理性/收费/DIP等。
- `title`：一句话问题。
- `fact`：仅写观察到的事实。
- `evidence_ids`：至少一个。
- `basis_refs`：知识库文档、页码/条款、政策文号。
- `reasoning`：事实→依据→初步判断。
- `counter_evidence`：反证或“暂无”。
- `severity`：HIGH/MEDIUM/LOW。
- `confidence`：HIGH/MEDIUM/LOW。
- `financial_impact`：`UNKNOWN`或金额、币种、计算口径。
- `status`：统一为`SUSPECTED_PENDING_REVIEW`。
- `next_verification`：下一步核验。
- `rectification_advice`：合规整改建议。
- `owner`、`due_date`、`review_result`、`closed_at`可为空。

禁止字段值：
- `CONFIRMED_VIOLATION`、`已违规`、`必须调码`、`补编码提分值`、`增加治疗凑费`。

## 4. 问题清单 CSV

列：
`finding_id,case_id,track,rule_id,category,title,fact,evidence_ids,basis_refs,severity,confidence,financial_impact,status,next_verification,rectification_advice,owner,due_date,review_result,closed_at`

## 5. 整改台账 CSV

列：
`rectification_id,finding_id,problem,root_cause,action,responsible_department,responsible_person,due_date,evidence_required,review_method,review_date,reviewer,result,closed_date,remarks`

整改动作只包括：核实事实、补齐真实证据、完善流程、培训、退费/冲正（经复核后）、制度修订、复查销号。不得包括倒签、补造、代签、调码凑费。

## 6. 正式报告结构

1. 摘要：病例数、资料数、双轨问题数、高中低风险数、覆盖限制。
2. 资料与方法：上传清单、提取方式、政策快照。
3. 病历书写缺陷清单。
4. 医保疑似违规线索清单。
5. 重点病例证据链分析。
6. 政策更新影响。
7. 整改建议与优先级。
8. 待补资料与待核事项。
9. 合规声明与签收栏。

## 7. 验收标准

- JSON可解析，必填字段完整。
- 证据ID全部存在。
- 规则ID全部在规则目录中。
- 每条问题有依据和反证。
- CSV与JSON数量一致。
- 无直接身份标识。
- 无诱导违规措辞。
- 未把病历缺陷直接等同医保违规。
