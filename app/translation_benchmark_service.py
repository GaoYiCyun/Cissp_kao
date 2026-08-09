from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path


def list_reports(directory: Path) -> list[dict]:
    if not directory.exists():
        return []

    reports: list[dict] = []
    for path in directory.glob("sample_translation_eval_*.json"):
        try:
            stat = path.stat()
        except OSError:
            continue
        reports.append(
            {"name": path.name, "path": path, "modified_at": datetime.fromtimestamp(stat.st_mtime)}
        )
    reports.sort(key=lambda item: (item["modified_at"], item["name"]), reverse=True)
    return reports


def load_report(directory: Path, report_name: str) -> dict | None:
    reports = {item["name"]: item for item in list_reports(directory)}
    selected = reports.get(report_name)
    if not selected:
        return None
    try:
        payload = json.loads(selected["path"].read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict) or not isinstance(payload.get("rows", []), list):
        return None
    payload["_report_name"] = selected["name"]
    payload["_report_modified_at"] = selected["modified_at"]
    return payload


def classify_row(row: dict) -> str:
    current_failed = bool(row.get("current_failures"))
    candidate_failed = bool(row.get("candidate_failures"))
    if current_failed and not candidate_failed:
        return "improved"
    if not current_failed and candidate_failed:
        return "regressed"
    if not current_failed and not candidate_failed:
        return "perfect"
    return "still_failing"


def summarize_rows(rows: list[dict]) -> dict[str, int]:
    summary = {
        "all": len(rows),
        "improved": 0,
        "regressed": 0,
        "perfect": 0,
        "still_failing": 0,
        "current_failed": 0,
        "candidate_failed": 0,
    }
    for row in rows:
        summary[classify_row(row)] += 1
        if row.get("current_failures"):
            summary["current_failed"] += 1
        if row.get("candidate_failures"):
            summary["candidate_failed"] += 1
    return summary
