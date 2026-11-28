"""Build the original 50-question bank without touching licensed/legacy banks."""
import argparse
from datetime import date
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "content" / "original_2026"
BANK_ID = "original-2026"
OUTPUT_FILES = (
    "questions-original-2026.json",
    "bank-manifest-original-2026.json",
    "review-data-original-2026.json",
)
DOMAIN_NAMES = {
    1: "Domain 1: 安全與風險管理", 2: "Domain 2: 資產安全",
    3: "Domain 3: 安全架構與工程", 4: "Domain 4: 通訊與網路安全",
    5: "Domain 5: 身分識別與存取管理 (IAM)", 6: "Domain 6: 安全評估與測試",
    7: "Domain 7: 安全營運", 8: "Domain 8: 軟體開發安全",
}
WEIGHTS = {"1": 16, "2": 10, "3": 13, "4": 13, "5": 13, "6": 12, "7": 13, "8": 10}
ALLOCATION = {"1": 8, "2": 5, "3": 7, "4": 7, "5": 6, "6": 6, "7": 6, "8": 5}
TASK_LIMITS = {1: 12, 2: 6, 3: 10, 4: 3, 5: 6, 6: 5, 7: 15, 8: 5}
NOTICE = "原創情境題，非 ISC2 官方試題或考試外流題。AI 編寫與編輯複審，不代表人工專家驗證、獨立盲測或正確率保證。"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def batch_fingerprint(items, sources):
    # A changed reference or answer invalidates the editorial sign-off too.
    return fingerprint({"items": items, "sources": sources})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def build(source_dir=SOURCE, *, bank_id=BANK_ID, allocation=None, first_id=2026001, notice=NOTICE):
    allocation = ALLOCATION if allocation is None else allocation
    total = sum(allocation.values())
    require(total > 0 and total % 10 == 0, "Expected complete ten-question batches")
    batch_count = total // 10
    registry = load(source_dir / "sources.json")
    require(registry["weights"] == WEIGHTS, "Unexpected outline weights")
    require(registry["allocation"] == allocation, "Unexpected question allocation")
    require(registry["outline"]["version"] == "2024-04-15", "Outline needs a new release review")
    reviews = load(source_dir / "batch_reviews.json")
    require(len(reviews["batches"]) == batch_count, "Unexpected editorial review count")
    by_batch = {r["batch"]: r for r in reviews["batches"]}
    require(set(by_batch) == set(range(1, batch_count + 1)), "Duplicate or missing review batches")
    questions = []
    seen_prompts = {"q": set(), "q_en": set()}
    for batch in range(1, batch_count + 1):
        items = load(source_dir / f"batch_{batch:02}.json")
        review = by_batch[batch]
        require(len(items) == 10, f"Batch {batch}: expected ten items")
        require(review.get("question_ids") == [item["id"] for item in items], f"Batch {batch}: review question IDs mismatch")
        require(review["content_sha256"] == batch_fingerprint(items, registry), f"Batch {batch}: stale editorial review")
        require(review["status"] == "editorial_pass" and not review["unresolved"], f"Batch {batch}: unresolved review")
        require(nonempty(review["notes"]) and nonempty(review["reviewer_type"]), f"Batch {batch}: missing review evidence")
        require(date.fromisoformat(review["reviewed_at"]) <= date.fromisoformat(registry["checked_at"]),
                f"Batch {batch}: review date is newer than release")
        for offset, item in enumerate(items):
            qid = first_id + (batch - 1) * 10 + offset
            require(type(item["id"]) is int and item["id"] == qid, f"Unexpected ID at batch {batch} offset {offset}")
            domain = item["domain_id"]
            require(type(domain) is int and domain in DOMAIN_NAMES, f"Q{qid}: invalid domain")
            task = re.fullmatch(r"([1-8])\.([1-9][0-9]?)", item["task_id"])
            require(task and int(task[1]) == domain and int(task[2]) <= TASK_LIMITS[domain], f"Q{qid}: invalid task")
            for field in ["topic", "q", "q_en", "exp", "exp_en"]:
                require(nonempty(item.get(field)), f"Q{qid}: missing {field}")
            for field in seen_prompts:
                normalized = re.sub(r"\W+", "", item[field]).casefold()
                require(normalized not in seen_prompts[field], f"Q{qid}: duplicate {field}")
                seen_prompts[field].add(normalized)
            options = item["options"]
            require(len(options) == 4 and item["ans"] in list("ABCD"), f"Q{qid}: invalid choices")
            for option in options:
                require(all(nonempty(option.get(k)) for k in ["zh", "en", "why"]), f"Q{qid}: incomplete option")
            for language in ["zh", "en"]:
                require(len({o[language].strip().casefold() for o in options}) == 4, f"Q{qid}: repeated option")
            explanation_text = " ".join([item['exp'], item['exp_en']] + [o['why'] for o in options])
            choice_text = " ".join(o['zh'] + ' ' + o['en'] for o in options)
            require(not re.search(r"(?:all|none|both) of the above|以上皆[是非]", choice_text, re.I), f"Q{qid}: order-dependent choice")
            require(not re.search(r"(?:option|answer|choice|選項|答案)\s*[A-D]\b", explanation_text, re.I), f"Q{qid}: fixed answer-letter reference")
            require(item["references"], f"Q{qid}: no reference")
            refs = []
            for ref in item["references"]:
                require(ref["source"] in registry["sources"] and nonempty(ref["section"]), f"Q{qid}: unknown reference")
                resolved = registry["sources"][ref["source"]]
                url = urlsplit(resolved["url"])
                require(url.scheme == "https" and url.hostname and not url.username, f"Q{qid}: unsafe reference URL")
                refs.append({**resolved, "section": ref["section"], "checked_at": review["reviewed_at"]})
            question = {k: item[k] for k in ["id", "q", "q_en", "ans", "exp", "exp_en", "domain_id", "task_id", "topic"]}
            if "item_type" in item:
                require(nonempty(item["item_type"]), f"Q{qid}: empty item type")
                question["item_type"] = item["item_type"]
            if "discussions" in registry:
                require(item.get("inspiration"), f"Q{qid}: missing discussion provenance")
                question["discussion_sources"] = []
                for key in item["inspiration"]:
                    require(key in registry["discussions"], f"Q{qid}: unknown discussion")
                    discussion = registry["discussions"][key]
                    url = urlsplit(discussion["url"])
                    require(url.scheme == "https" and url.hostname == "www.reddit.com" and
                            url.path.startswith("/r/cissp/comments/") and not url.username and not url.password,
                            f"Q{qid}: invalid discussion URL")
                    require(all(nonempty(discussion.get(k)) for k in ["title", "published_at", "checked_at", "kind", "note"]),
                            f"Q{qid}: incomplete discussion provenance")
                    question["discussion_sources"].append(deepcopy(discussion))
            question.update({
                "num": qid - first_id + 1, "detailed_exp": item["exp"],
                "domain": DOMAIN_NAMES[domain], "practice_test": None,
                "source_bank": bank_id, "source_page": 0,
                "source_reference": " ; ".join(f"{r['title']} / {r['section']}" for r in refs),
                "references": refs, "outline_version": registry["outline"]["version"],
                "content_status": "approved", "reviewer_type": "agent_editorial",
                "quality_flags": ["original_ai_authored", "ai_editorial_review", "references_attached"],
                "shuffle_safe": True, "is_translated": True,
                "editorial_review": {
                    "batch": batch, "reviewed_at": review["reviewed_at"],
                    "reviewer_type": review["reviewer_type"], "independent_validation": False,
                    "notes": review["notes"],
                },
            })
            for letter, option in zip("abcd", options):
                question[letter] = option["zh"]
                question[f"{letter}_en"] = option["en"]
                question[f"opt_{letter}_exp"] = option["why"]
            question["content_hash"] = fingerprint(question)
            questions.append(question)
    counts = dict(sorted(Counter(str(q["domain_id"]) for q in questions).items()))
    require(counts == allocation, f"Domain allocation mismatch: {counts}")
    require(max(Counter(q["ans"] for q in questions).values()) <= (total * 3 + 9) // 10, "Excessive answer-position imbalance")
    manifest = {
        "version": fingerprint([q["content_hash"] for q in questions])[:16], "bank_id": bank_id,
        "source_questions": total, "published_questions": total, "excluded_questions": 0,
        "status_counts": {"approved": total, "provisional": 0},
        "domain_counts": counts, "approved_domains": counts,
        "question_hashes": {str(q["id"]): q["content_hash"] for q in questions}, "aliases": {},
        "outline": registry["outline"], "domain_weights": WEIGHTS,
        "allocation_method": registry["allocation_method"],
        "reviewed_at": registry["checked_at"], "notice": notice,
    }
    report = {
        "schema_version": 1, "bank_version": manifest["version"], "notice": notice,
        "domain_counts": counts, "domain_weights": WEIGHTS,
        "task_coverage": dict(sorted(Counter(q["task_id"] for q in questions).items())),
        "issue_counts": {}, "batches": deepcopy(reviews["batches"]), "items": [],
    }
    if any("item_type" in q for q in questions):
        report["item_type_counts"] = dict(sorted(Counter(q.get("item_type", "legacy_unclassified") for q in questions).items()))
    for q in questions:
        lengths = [len(q[k]) for k in "abcd"]
        correct = ord(q["ans"]) - ord("A")
        issues = ["answer_length_cue"] if lengths[correct] > max(n for i, n in enumerate(lengths) if i != correct) else []
        report["items"].append({"id": q["id"], "status": "approved", "issues": issues, "original": None, "related_ids": []})
    report["issue_counts"] = dict(Counter(issue for row in report["items"] for issue in row["issues"]))
    return questions, manifest, report


def write_outputs(check=False, root=ROOT, source_dir=SOURCE, **build_options):
    payloads = build(source_dir, **build_options)
    bank_id = build_options.get("bank_id", BANK_ID)
    output_files = (f"questions-{bank_id}.json", f"bank-manifest-{bank_id}.json", f"review-data-{bank_id}.json")
    for directory in [root, root / "dist_static"]:
        if not check:
            directory.mkdir(parents=True, exist_ok=True)
        for filename, payload in zip(output_files, payloads):
            path = directory / filename
            text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
            if check:
                require(path.exists() and path.read_text(encoding="utf-8") == text, f"Stale or missing output: {path}")
            else:
                path.write_text(text, encoding="utf-8")
    print(f"{bank_id} {'checked' if check else 'built'}: {len(payloads[0])} questions, domains {payloads[1]['domain_counts']}")
    return payloads


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    write_outputs(check=parser.parse_args().check)
