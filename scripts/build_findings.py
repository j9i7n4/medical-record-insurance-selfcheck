#!/usr/bin/env python3
"""Validate findings and generate JSON, CSV, Markdown report and rectification register."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

TRACKS = {"MEDICAL_RECORD_DEFECT", "INSURANCE_SUSPECTED_RISK"}
SEVERITIES = {"HIGH", "MEDIUM", "LOW"}
CONFIDENCES = {"HIGH", "MEDIUM", "LOW"}
REQUIRED = [
    "finding_id", "case_id", "track", "rule_id", "rule_version", "category", "title",
    "fact", "evidence_ids", "basis_refs", "reasoning", "counter_evidence", "severity",
    "confidence", "financial_impact", "status", "next_verification", "rectification_advice",
]
CSV_FIELDS = REQUIRED + ["owner", "due_date", "review_result", "closed_at"]
BANNED_PATTERNS = [
    re.compile(r"已违规"),
    re.compile(r"CONFIRMED_VIOLATION", re.I),
    re.compile(r"(建议|应当|必须|可以).{0,12}(倒签|代签|补造|伪造)"),
    re.compile(r"(建议|应当|必须|可以).{0,12}(调整诊断|调整手术|调码|凑费|补编码)"),
]


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate(findings, evidence_ids=None):
    errors = []
    if not isinstance(findings, list):
        return ["findings顶层必须是数组"]
    seen_ids = set()
    for index, item in enumerate(findings, start=1):
        if not isinstance(item, dict):
            errors.append(f"第{index}项不是对象")
            continue
        for key in REQUIRED:
            if key not in item or item[key] in (None, "", []):
                errors.append(f"第{index}项缺少字段：{key}")
        fid = item.get("finding_id", f"第{index}项")
        if not re.fullmatch(r"F\d{3,}", str(item.get("finding_id", ""))):
            errors.append(f"{fid}: finding_id格式错误")
        if item.get("finding_id") in seen_ids:
            errors.append(f"{fid}: finding_id重复")
        seen_ids.add(item.get("finding_id"))
        if item.get("track") not in TRACKS:
            errors.append(f"{fid}: track非法")
        if item.get("severity") not in SEVERITIES:
            errors.append(f"{fid}: severity非法")
        if item.get("confidence") not in CONFIDENCES:
            errors.append(f"{fid}: confidence非法")
        if item.get("status") != "SUSPECTED_PENDING_REVIEW":
            errors.append(f"{fid}: status必须为SUSPECTED_PENDING_REVIEW")
        if not isinstance(item.get("evidence_ids"), list) or not item.get("evidence_ids"):
            errors.append(f"{fid}: evidence_ids必须是非空数组")
        if not isinstance(item.get("basis_refs"), list) or not item.get("basis_refs"):
            errors.append(f"{fid}: basis_refs必须是非空数组")
        if evidence_ids is not None:
            missing = [eid for eid in item.get("evidence_ids", []) if eid not in evidence_ids]
            if missing:
                errors.append(f"{fid}: 证据ID不存在：{','.join(missing)}")
        text = json.dumps(item, ensure_ascii=False)
        for pattern in BANNED_PATTERNS:
            if pattern.search(text):
                errors.append(f"{fid}: 含越界或诱导性表述：{pattern.pattern}")
                break
    return errors


def write_csv(path: Path, rows, fieldnames):
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def build_report(findings, case_id):
    counts = Counter(item["severity"] for item in findings)
    track_counts = Counter(item["track"] for item in findings)
    lines = [
        f"# 病历内涵医保自查报告（{case_id}）",
        "",
        "> 本报告为AI辅助自查线索，不构成最终违规定性、处罚或拒付依据。所有问题须人工复核。",
        "",
        "## 一、摘要",
        f"- 问题总数：{len(findings)}",
        f"- 病历书写缺陷：{track_counts.get('MEDICAL_RECORD_DEFECT', 0)}",
        f"- 医保疑似违规线索：{track_counts.get('INSURANCE_SUSPECTED_RISK', 0)}",
        f"- 高风险：{counts.get('HIGH', 0)}；中风险：{counts.get('MEDIUM', 0)}；低风险：{counts.get('LOW', 0)}",
        "",
        "## 二、病历书写缺陷",
    ]
    record_rows = [x for x in findings if x["track"] == "MEDICAL_RECORD_DEFECT"]
    if not record_rows:
        lines.append("未发现需要列示的病历书写缺陷。")
    for item in record_rows:
        lines.extend([
            "",
            f"### {item['finding_id']}　{item['title']}",
            f"- 规则：{item['rule_id']} {item['rule_version']}",
            f"- 事实：{item['fact']}",
            f"- 证据：{'；'.join(item['evidence_ids'])}",
            f"- 依据：{'；'.join(item['basis_refs'])}",
            f"- 推理：{item['reasoning']}",
            f"- 反证：{item['counter_evidence']}",
            f"- 风险：{item['severity']} / 置信度：{item['confidence']}",
            f"- 待核：{item['next_verification']}",
            f"- 整改建议：{item['rectification_advice']}",
        ])
    lines.extend(["", "## 三、医保疑似违规线索"])
    insurance_rows = [x for x in findings if x["track"] == "INSURANCE_SUSPECTED_RISK"]
    if not insurance_rows:
        lines.append("未发现需要列示的医保疑似违规线索。")
    for item in insurance_rows:
        lines.extend([
            "",
            f"### {item['finding_id']}　{item['title']}",
            f"- 规则：{item['rule_id']} {item['rule_version']}",
            f"- 事实：{item['fact']}",
            f"- 证据：{'；'.join(item['evidence_ids'])}",
            f"- 依据：{'；'.join(item['basis_refs'])}",
            f"- 推理：{item['reasoning']}",
            f"- 反证：{item['counter_evidence']}",
            f"- 风险：{item['severity']} / 置信度：{item['confidence']}",
            f"- 金额影响：{item['financial_impact']}",
            f"- 待核：{item['next_verification']}",
            f"- 整改建议：{item['rectification_advice']}",
        ])
    lines.extend([
        "",
        "## 四、合规声明",
        "本报告只识别病历书写缺陷和医保疑似违规线索。最终事实认定、收费定性和处理决定由医院医保办、病案部门及经办机构按程序作出。报告不建议倒签、补造、代签、调整编码或凑费。",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="校验并生成病历自查清单")
    parser.add_argument("--input", required=True, help="findings JSON")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--evidence", default="", help="可选：evidence_units JSON，用于校验证据ID")
    args = parser.parse_args()

    input_path = Path(args.input)
    findings = load_json(input_path)
    evidence_ids = None
    if args.evidence:
        evidence = load_json(Path(args.evidence))
        if not isinstance(evidence, list):
            raise SystemExit("evidence文件顶层必须是数组")
        evidence_ids = {item.get("evidence_id") for item in evidence}
    errors = validate(findings, evidence_ids)
    if errors:
        print("VALIDATION_FAILED")
        for error in errors:
            print("-", error)
        return 1

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    ordered = sorted(findings, key=lambda x: ({"HIGH": 0, "MEDIUM": 1, "LOW": 2}[x["severity"]], x["finding_id"]))
    case_ids = {x["case_id"] for x in ordered}
    case_id = sorted(case_ids)[0] if len(case_ids) == 1 else "MULTI_CASE"

    validated_path = output_dir / "findings_validated.json"
    validated_path.write_text(json.dumps(ordered, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_rows = []
    for item in ordered:
        row = dict(item)
        row["evidence_ids"] = ";".join(item["evidence_ids"])
        row["basis_refs"] = "；".join(item["basis_refs"])
        csv_rows.append(row)
    write_csv(output_dir / "问题清单.csv", csv_rows, CSV_FIELDS)

    rectification_fields = [
        "rectification_id", "finding_id", "problem", "root_cause", "action",
        "responsible_department", "responsible_person", "due_date", "evidence_required",
        "review_method", "review_date", "reviewer", "result", "closed_date", "remarks",
    ]
    rectification_rows = []
    for index, item in enumerate(ordered, start=1):
        rectification_rows.append({
            "rectification_id": f"RT{index:03d}",
            "finding_id": item["finding_id"],
            "problem": item["title"],
            "root_cause": "待核实",
            "action": item["rectification_advice"],
            "responsible_department": item.get("owner", ""),
            "responsible_person": "",
            "due_date": item.get("due_date", ""),
            "evidence_required": item["next_verification"],
            "review_method": "人工复核",
            "review_date": "",
            "reviewer": "",
            "result": "PENDING",
            "closed_date": "",
            "remarks": "",
        })
    write_csv(output_dir / "整改台账.csv", rectification_rows, rectification_fields)

    report_path = output_dir / "自查报告.md"
    report_path.write_text(build_report(ordered, case_id), encoding="utf-8")
    print(json.dumps({
        "status": "PASS",
        "finding_count": len(ordered),
        "outputs": [str(validated_path), str(output_dir / "问题清单.csv"), str(output_dir / "整改台账.csv"), str(report_path)],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
