---
name: medical-record-insurance-selfcheck
description: 用于医院人工上传首次病程记录、出院记录、结算清单、医嘱单、住院志、日常病程、护理记录、知情同意、检查检验报告、收费明细等病历内涵后，生成“病历书写缺陷”和“医保疑似违规线索”双轨清单、原文依据、风险分级、整改建议与整改台账。支持图片、PDF、Word、Excel、CSV、JSON、TXT等输入；适用于一级医院日常自查、飞检前核查、DIP病历与结算清单一致性检查，以及动态政策更新后的规则复核。
agent_created: true
---

# 病历内涵医保违规自查技能

## 目标

把人工上传的病历内涵转化为**可追溯、可复核、可整改**的问题清单。坚持“先固定事实，再匹配规则，最后形成线索”；AI只识别病历书写缺陷和医保疑似违规线索，不作最终违规定性，不指导补造病历、倒签时间、调整编码或凑费。

## 知识库定位

本仓库默认不包含官方政策原文或医院内部资料。运行时通过 `--knowledge-base` 指向使用者本地的知识库目录；该目录应包含 `07-动态政策跟踪.md` 及适用的政策、价格目录和病历规范资料。

优先读取：

1. `14-湖北省病历书写规范2025与医保自查.md`：病历时限、签名、修改、知情同意、病案首页、医嘱—执行—报告—收费四吻合。
2. `01-违规问题分类体系与判定标准.md`：违规分类与四维判定。
3. `02-DIP支付与结算清单规范.md`：DIP诊断、结算清单、高编高套、分解住院。
4. `03-一级医院自查实务与飞检重点.md`：一级医院重点场景。
5. `05-价格药品耗材与追溯码规范.md`、`08`、`09`、`13`：收费项目内涵与价格口径。
6. `07-动态政策跟踪.md`：运行前必须检查新增政策。
7. 需要原文定位时优先使用原始文件及页码索引。若知识库中存在扫描件，逐页识读多少标多少，不得把关键页识读称为全文OCR。

未配置本地知识库时，脚本仍可完成资料清单、发现项校验和报告生成；政策扫描与最终收费定性必须由使用者补充权威资料后完成。

## 触发场景

- 用户上传一份或多份病历内涵，要求查病历书写问题。
- 用户要求查医保疑似违规、过度诊疗、重复收费、虚构服务、DIP高低套或结算清单异常。
- 用户要求生成问题清单、依据、整改建议、整改台账或飞检准备材料。
- 用户要求把新增政策应用到既往病历自查规则。

## 强制边界

1. **双轨输出**：每条问题必须标记 `病历书写缺陷` 或 `医保疑似违规线索`；同一事实可产生两条，但必须分别论证。
2. **四步论证**：病历事实 → 收费/结算事实 → 政策依据 → 影响与待核事项。缺少任一步，只能写“证据不足，待补核”，不能写“已违规”。
3. **只做线索**：统一使用“疑似”“待核”“建议复核”；最终定性由医院医保办、病案部门和经办机构按程序作出。
4. **禁止诱导**：不得建议调整诊断/手术编码、增加治疗凑费、补编码提分值、倒签、代签、补造病历或掩盖修改痕迹。
5. **最小必要**：默认脱敏，不输出姓名、身份证号、手机号、详细住址等直接标识；用病例编号替代。
6. **收费定性回本地**：病历规范不是收费目录。项目能否收费、如何叠加、计价单位、除外内容，必须回黄冈现行价格目录和医保政策。
7. **本期不接HIS**：不连接医院管理系统、不读取院内数据库、不做接口同步。病例、医嘱、收费、结算事实全部来自人工上传的静态材料；缺少上传材料时明确写“资料未提供”，不得假设系统内存在。
8. **扫描件诚实标注**：逐页识读多少标多少；不能把关键页识读称为全文OCR。药名、数值、签名、表格扣分须回看原图。
9. **政策版本隔离**：新政策先进入待审核变更卡，不自动覆盖旧规则；保留生效日、适用层级和版本号。

## 工作流程

### 第1步：授权、脱敏与资料清点

1. 确认用户有权提交和处理这些资料；发现直接标识时先脱敏。
2. 建立病例目录，建议结构：`output/<case_id>/01_manifest/、02_evidence/、03_findings/、04_report/、05_rectification/`。
3. 对每个文件记录：文件编号、原名、格式、大小、SHA256、页/表/段数量、资料类型、提取状态、不可读页/单元格。
4. 使用 `scripts/intake_manifest.py` 生成清单；脚本只计算哈希和元数据，不解析病历内容。
5. 对缺件列“待补资料”：如只有结算清单没有病历，只能做清单内部质控，不能判断诊疗真实性。

### 第2步：按格式路由提取

严格按 `references/format_routing.md` 执行：

- PDF：调用 `workbuddy-pdf`；扫描页渲染后用视觉识读，记录PDF页码。
- Word：调用 `workbuddy-local-office-edit`或宿主可用Word通道；记录段落号/表格号/页码。
- Excel/CSV：调用 `workbuddy-sheetagent`；记录工作表、行号、列名。
- 图片：逐张视觉识读，记录图片编号和区域；拼接图必须标顺序。
- TXT/JSON：本地只读解析，记录行号或JSON路径。

每个证据单元至少包含：`evidence_id`、`source_id`、`location`、`record_type`、`event_time`、`actor`、`verbatim_excerpt`、`normalized_fact`、`extraction_method`、`confidence`。模板见 `assets/evidence_units.schema.json`。

### 第3步：构建病例事实表

将证据整理为六张事实表：

1. **时间线**：入院、首次病程、查房、会诊、手术、抢救、检查、报告、出院、签名、修改。
2. **诊断表**：入院/出院/首页/结算清单诊断、编码、顺序、支持证据。
3. **医嘱执行表**：药品、检查、治疗、护理的医嘱时间、频次、停止时间、执行时间、报告时间。
4. **收费表**：项目名称/编码、数量、单位、单价、金额、收费时间、开单/执行人员。
5. **手术/知情同意表**：指征、讨论、核查、麻醉、手术记录、告知签署、耗材、输血。
6. **病案首页/DIP表**：主要诊断、手术操作、住院/监护/护理天数、费用分类、入组信息。

事实之间不得互相覆盖；冲突要同时保留。

### 第4步：运行双轨规则

按 `references/rule_catalog.md` 逐条检查。每条规则记录：

- `rule_id`、`rule_version`、`track`、`category`；
- 命中事实和反证；
- 证据单元编号；
- 知识库依据文档和页码/条款；
- 推理链；
- 严重度、置信度、金额影响；
- 待核动作和整改建议。

规则命中不是违规结论。必须检查合理急诊补记、跨日执行、退费冲正、报告延迟、政策生效时间等反证。

### 第5步：联动动态政策

1. 运行前读取 `07-动态政策跟踪.md`，记录本次`policy_snapshot`日期和文件哈希。
2. 使用 `scripts/policy_scan.py` 按病例关键词筛选候选政策。
3. 对候选政策核对：发布机关、文号、生效日、适用地区、医院级别、是否溯及既往。
4. 生成政策变更卡：`change_id`、影响规则、旧口径、新口径、生效日、回归样例、审核状态。
5. 未审核政策只作“提示可能影响”，不得直接改变病例结论。流程见 `references/policy_update.md`。

### 第6步：生成问题清单与整改台账

1. 用 `assets/findings.schema.json` 校验发现项。
2. 用 `scripts/build_findings.py` 生成：
   - `findings.json`：完整证据链；
   - `问题清单.csv`：可筛选台账；
   - `自查报告.md`：摘要、双轨清单、依据、待核事项；
   - `整改台账.csv`：责任人、期限、措施、复查、销号。
3. 用户未指定格式且要求正式报告时，按Office路由生成DOCX/XLSX；不得用Markdown替代用户明确要求的Word/Excel。
4. 报告结构见 `assets/report_outline.md`，字段口径见 `references/output_contract.md`。

### 第7步：质量复核与交付

交付前逐项检查：

- 每条问题有原文位置和知识库依据；
- 病历缺陷与医保线索没有混为一谈；
- 没有“已违规”“必须调码”等越界结论；
- 没有建议补造、倒签、代签、凑费；
- 金额未知就写“待核算”，不猜；
- 扫描页、不可读页、缺件均列入覆盖说明；
- 政策版本和运行时间已记录；
- CSV行数与JSON发现项数一致；
- 合成样例测试通过。

## 快速命令

在技能目录执行：

```bash
python scripts/intake_manifest.py --case-id CASE001 --output output/CASE001/01_manifest -- <files...>
python scripts/intake_manifest.py --case-id CASE001 --policy-log /path/to/knowledge-base/07-动态政策跟踪.md --output output/CASE001/01_manifest -- <files...>
python scripts/policy_scan.py --knowledge-base /path/to/knowledge-base --input output/CASE001/02_evidence/case_facts.json --output output/CASE001/03_findings/policy_candidates.json
python scripts/build_findings.py --input output/CASE001/03_findings/findings.json --evidence output/CASE001/02_evidence/evidence_units.json --output-dir output/CASE001/03_findings
python scripts/self_test.py
```

需要 Python 3.10 及以上版本；Windows 可使用已安装的 Python 3.12，无需依赖本机固定路径。

## 资源

- `references/rule_catalog.md`：双轨规则、证据要求、反证和依据。
- `references/output_contract.md`：发现项、报告、整改台账字段。
- `references/format_routing.md`：图片/PDF/Word/Excel等提取与定位规则。
- `references/policy_update.md`：动态政策变更卡与回归流程。
- `references/privacy_and_compliance.md`：脱敏、权限、留存与审计。
- `assets/*.schema.json`：输入输出JSON Schema。
- `assets/*.csv`：清单与整改模板。
- `assets/report_outline.md`：正式报告骨架。
- `scripts/*.py`：清单、校验、输出和政策候选脚本。
- `examples/synthetic_evidence.json`、`examples/synthetic_findings.json`：合成测试病例，不含真实患者信息。
- `examples/sample_knowledge_base/07-动态政策跟踪.md`：仅用于测试政策扫描的虚构样例，不是政策依据。
