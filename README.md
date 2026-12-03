# Medical Record Insurance Selfcheck Skill

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![No HIS Connection](https://img.shields.io/badge/HIS-not%20connected-success.svg)](SKILL.md)

**病历内涵医保违规自查 AI 技能**：面向医院医保办、病案科、医务科和质控部门，对人工上传的病历资料进行离线/受控环境核查，输出“病历书写缺陷”和“医保疑似违规线索”双轨清单、原文依据、风险分级、待核事项与整改台账。

> 本项目仅提供辅助自查与线索识别，不构成最终违规定性、处罚、拒付或医疗建议。所有结果必须由有权限的人员复核。

## 为什么需要这个技能

原始病历资料格式多样、证据分散，人工逐页核对耗时长，而且容易把“病历书写缺陷”和“医保违规线索”混为一谈。本技能将核查过程拆成可审计的步骤：

```text
人工上传资料 → 脱敏与清点 → 格式路由提取 → 构建病例事实
→ 双轨规则匹配 → 政策候选复核 → 问题清单/报告/整改台账
```

核心原则：**先固定事实，再匹配规则，最后形成线索；没有完整证据链就不下违规结论。**

## 主要能力

- 支持图片、PDF、Word、Excel、CSV、JSON、TXT 等人工上传材料。
- 覆盖首次病程、出院记录、结算清单、医嘱单、住院志、日常病程、护理记录、知情同意、检查检验报告和收费明细。
- 每条发现项保留文件、页码/段落/工作表/单元格等证据位置。
- 双轨输出：
  - `MEDICAL_RECORD_DEFECT`：时限、频次、签名、修改留痕、知情同意、病案首页完整性等。
  - `INSURANCE_SUSPECTED_RISK`：诊断依据不足、诊断与编码不一致、有收费无报告、停药后收费、护理天数异常、重复分解收费、DIP 高低套待核等。
- 自动生成：
  - `findings_validated.json`：完整证据链；
  - `问题清单.csv`：可筛选问题台账；
  - `整改台账.csv`：责任科室、期限、措施、复查和销号；
  - `自查报告.md`：摘要、双轨清单、依据、待核事项与合规声明。
- 与本地动态政策日志联动：新政策只生成候选和变更提示，**不会自动覆盖旧规则**。
- **本期不接 HIS**：不连接医院管理系统、不读取院内数据库、不做接口同步。

## 快速开始

### 环境要求

- Python 3.10 及以上；
- 核心脚本仅使用 Python 标准库；
- PDF、Word、Excel、图片的内容提取由宿主 AI 环境按 `references/format_routing.md` 路由完成。

### 1. 生成资料清单

```bash
python scripts/intake_manifest.py \
  --case-id CASE001 \
  --output output/CASE001/01_manifest \
  -- /path/to/首次病程记录.pdf /path/to/结算清单.xlsx
```

可选：绑定本地政策日志，记录政策快照哈希。

```bash
python scripts/intake_manifest.py \
  --case-id CASE001 \
  --policy-log /path/to/knowledge-base/07-动态政策跟踪.md \
  --output output/CASE001/01_manifest \
  -- /path/to/首次病程记录.pdf /path/to/结算清单.xlsx
```

### 2. 整理证据与发现项

按以下 Schema 创建证据单元和发现项：

- `assets/evidence_units.schema.json`
- `assets/findings.schema.json`

合成样例：

- `examples/synthetic_evidence.json`
- `examples/synthetic_findings.json`

### 3. 生成问题清单和报告

```bash
python scripts/build_findings.py \
  --input examples/synthetic_findings.json \
  --evidence examples/synthetic_evidence.json \
  --output-dir output/CASE001/03_findings
```

### 4. 扫描动态政策候选

```bash
python scripts/policy_scan.py \
  --knowledge-base /path/to/knowledge-base \
  --input output/CASE001/02_evidence/case_facts.json \
  --output output/CASE001/03_findings/policy_candidates.json
```

`--knowledge-base` 指向的目录必须包含 `07-动态政策跟踪.md`。候选结果默认状态为 `PENDING_MANUAL_REVIEW`，人工核对发布机关、文号、生效日、适用地区、医院级别和是否溯及既往后，才能进入规则版本。

### 5. 运行测试

```bash
python scripts/self_test.py
```

测试使用虚构病例和虚构政策样例，不读取真实病历，也不依赖医院内部知识库。

## 输出字段

每条发现项至少包括：

- 规则编号与版本；
- 病历事实、收费/结算事实；
- 证据单元编号；
- 政策依据文档与页码/条款；
- 推理链与反证；
- 严重度、置信度、金额影响；
- 待核动作与整改建议；
- 人工复核与销号状态。

完整字段见 `references/output_contract.md`。

## 规则目录

| 规则组 | 核查重点 |
|---|---|
| `WR-*` | 病历书写的时限、频次、签名、修改、知情同意、病案首页 |
| `PI-*` | 医保疑似违规的诊疗真实性、收费一致性、DIP 诊断与结算清单 |
| `DX-*` | 诊断依据、诊断顺序、编码与病历一致性 |
| `ORD-*` | 医嘱—执行—报告—收费证据链 |
| `PRC-*` | 收费项目内涵、重复分解、计价单位与叠加 |
| `NUR-*` | 护理等级、监护天数、病情与收费一致性 |
| `CON-*` | 知情同意、手术安全核查、核心制度记录 |
| `DIP-*` | 入组、主要诊断、手术操作、费用与分值相关待核线索 |

规则仅用于定位问题，不能替代本地价格目录、医保政策原文和人工判断。

## 隐私与合规

- 默认本地或医院受控环境处理；
- 输出前脱敏姓名、身份证号、手机号、详细住址等直接标识；
- 住院号、病案号、结算号使用病例别名或哈希替代；
- 不上传真实病历到无关外部服务；
- 不生成倒签、代签、补造、篡改、调码凑费或补编码提分值等建议；
- 发现敏感信息泄露风险时停止输出，按院内制度处理。

详见 `references/privacy_and_compliance.md` 与 [SECURITY.md](SECURITY.md)。

## 动态政策更新

推荐流程：

1. 读取本地 `07-动态政策跟踪.md`；
2. 提取正文、文号、生效日、适用层级和影响项目；
3. 与现有规则目录匹配，生成政策变更卡；
4. 用历史合成样例和真实复核案例做回归测试；
5. 人工审核后升级规则版本；
6. 保留旧版本、生效日期和适用范围。

未完成上述核对的政策只能提示“可能影响”，不得直接改变病例结论。

## 项目结构

```text
.
├── SKILL.md
├── references/          # 规则、格式路由、输出契约、政策更新、隐私合规
├── assets/              # JSON Schema、CSV 模板、报告骨架
├── scripts/             # 清单、校验、报告、政策候选和自测脚本
├── examples/            # 合成病例与虚构政策样例
├── README.md
├── LICENSE
├── CONTRIBUTING.md
└── SECURITY.md
```

## 已知限制

- 本仓库不包含官方政策原文、医院内部知识库或真实病历；收费定性必须使用使用者所在地现行权威资料。
- 扫描件识读覆盖范围必须如实标注，不能把关键页识读称为全文 OCR。
- 图片中的药名、数值、签名和表格扣分须回看原图。
- AI 线索不能作为处罚、拒付或追责的唯一依据。
- 本项目不替代医院医保办、病案部门、医师和经办机构的专业复核。

## 许可证

本项目采用 [MIT License](LICENSE)。软件按“原样”提供，不提供任何明示或默示担保。
