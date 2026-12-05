"""
Build questions.json, bank-manifest.json (root + dist_static) and sync data/cissp.db
for the CISSP Official (ISC)2 Practice Tests, 3rd edition.
"""
import hashlib
import json
import re
import sqlite3
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.precision_review import apply_reviews
from scripts.build_original_bank import write_outputs as write_original_outputs
from scripts.build_reddit_bank import write_outputs as write_reddit_outputs
CONTENT = ROOT / "content"
CLEAN_FILE = CONTENT / "official_practice_tests_3rd_clean_en.json"
TRANSLATED_FILE = CONTENT / "official_practice_tests_3rd_translated.json"
OVERRIDES_FILE = CONTENT / "official_bank_overrides.json"
REWRITES_FILE = CONTENT / "official_bank_rewrites.json"
REPORT_FILE = CONTENT / "official_bank_build_report.json"
FIGURES_FILE = CONTENT / "official_bank_figures.json"
FIGURE_INV_FILE = CONTENT / "official_bank_figure_inventory.json"
FIGURE_TEXT_FIXES_FILE = CONTENT / "official_bank_figure_text_fixes.json"
CURRENCY_FILE = CONTENT / "currency_audit.json"
TRANSLATION_FIXES_FILE = CONTENT / "translation_fixes.json"
STATIC_OUTPUT_FILE = ROOT / "questions.json"
MANIFEST_FILE = ROOT / "bank-manifest.json"
DB_PATH = ROOT / "data" / "cissp.db"

DOMAIN_NAMES = {
    1: "Domain 1: 安全與風險管理",
    2: "Domain 2: 資產安全",
    3: "Domain 3: 安全架構與工程",
    4: "Domain 4: 通訊與網路安全",
    5: "Domain 5: 身分識別與存取管理 (IAM)",
    6: "Domain 6: 安全評估與測試",
    7: "Domain 7: 安全營運",
    8: "Domain 8: 軟體開發安全",
}
DIGEST_FIELDS = ['q', 'q_en', 'a', 'b', 'c', 'd', 'ans', 'exp', 'detailed_exp',
                 'opt_a_exp', 'opt_b_exp', 'opt_c_exp', 'opt_d_exp', 'domain']
ZH_SCENARIO_TAIL = re.compile(r"\s*(對於問題|使用你對|使用您對|請參考以下|請使用以下).*$", re.S)

def digest(q):
    content = {k: q.get(k, '') for k in DIGEST_FIELDS}
    content.update({k: q[k] for k in ['a_en', 'b_en', 'c_en', 'd_en', 'source_reference', 'quality_flags', 'image', 'scenario_group', 'scenario_index', 'scenario_size', 'precision_review'] if k in q})
    return hashlib.sha256(json.dumps(content, ensure_ascii=False, sort_keys=True).encode()).hexdigest()

def load(path):
    return json.loads(path.read_text(encoding="utf-8"))

def build(apply_precision=True):
    clean = load(CLEAN_FILE)
    translations = {item["id"]: item for item in load(TRANSLATED_FILE)}
    ov = load(OVERRIDES_FILE)
    rewrites = load(REWRITES_FILE) if REWRITES_FILE.exists() else {}
    figures = load(FIGURES_FILE) if FIGURES_FILE.exists() else {}
    figure_inventory = set(load(FIGURE_INV_FILE)) if FIGURE_INV_FILE.exists() else set()
    text_fixes = load(FIGURE_TEXT_FIXES_FILE) if FIGURE_TEXT_FIXES_FILE.exists() else {}

    domains = {int(k): v for k, v in ov["domains"].items()}
    figure_missing = set(ov.get("figure_missing", []))
    figure_missing.update(figure_inventory)

    scenario_of = {}
    for s in ov.get("scenarios", []):
        for qid in s["question_ids"]:
            scenario_of[qid] = s

    questions, excluded = [], []
    for src in clean:
        qid, ch = src["id"], src["chapter"]
        src = {**src, **ov["en_fixes"].get(str(qid), {})}
        
        # Apply figure text fixes for official bank
        if str(qid) in text_fixes:
            src.update(text_fixes[str(qid)])
            
        if "stem" in src:
            src["q_en"] = src.pop("stem")
        for k in "abcd":
            if k in src:
                src[f"{k}_en"] = src.pop(k)
        if "exp" in src:
            src["exp_en"] = src.pop("exp")
        if "key" in src:
            src["ans"] = src.pop("key")

        is_rewritten = str(qid) in rewrites
        if is_rewritten:
            rw = rewrites[str(qid)]
            src["q_en"] = rw["q_en"]
            for k in "abcd":
                src[f"{k}_en"] = rw[f"{k}_en"]
            src["ans"] = rw["ans"]
            src["exp_en"] = rw["exp_en"]
            src["option_count"] = 4

        reason = None
        if not src["ans"]:
            reason = "matching_or_no_single_answer"
        elif "," in src["ans"]:
            reason = "multi_select"
        elif src.get("option_count", 4) != 4:
            reason = "not_four_options"
        if reason:
            excluded.append({"id": qid, "reason": reason, "book_answer": src["ans"],
                             "source_reference": src["source_reference"]})
            continue

        if is_rewritten:
            rw = rewrites[str(qid)]
            zh = {k: rw[f"{k}_zh"] for k in "abcd"}
            q_zh = rw["q_zh"]
            q_en = rw["q_en"]
            exp_zh = rw["exp_zh"]
        else:
            tr = {**translations.get(qid, {}), **ov["zh_fixes"].get(str(qid), {})}
            zh = {k: (tr.get(f"{k}_zh") or "").strip() for k in "abcd"}
            for k in "abcd":
                if not zh[k]:
                    zh[k] = src.get(f"{k}_en", "")
                elif src.get("_scenario_tail_removed") or ZH_SCENARIO_TAIL.search(zh[k]):
                    zh[k] = ZH_SCENARIO_TAIL.sub("", zh[k]).strip() or src.get(f"{k}_en", "")
            q_zh = (src.get("q") or tr.get("q_zh") or src.get("q_en", "")).strip()
            q_en = src.get("q_en", "")
            exp_zh = (tr.get("exp_zh") or src.get("exp_en", "")).strip()

        flags = ["official_book_answer_key"]
        if is_rewritten:
            flags.append("rewritten_single_answer")
        
        scen = scenario_of.get(qid)
        scenario_fields = {}
        if scen:
            q_zh = f"【情境】{scen['zh']}\n\n【題目】{q_zh}"
            q_en = f"[Scenario] {scen['en']}\n\n[Question] {q_en}"
            flags.append("scenario_restored")
            scenario_fields["scenario_group"] = "S" + str(scen["question_ids"][0])
            scenario_fields["scenario_index"] = scen["question_ids"].index(qid) + 1
            scenario_fields["scenario_size"] = len(scen["question_ids"])
            
        if qid in figure_missing and str(qid) not in figures:
            flags.append("figure_missing")
        if str(qid) in ov["en_fixes"] or str(qid) in ov["zh_fixes"]:
            flags.append("corrected")

        if 1 <= ch <= 8:
            d_id = ch
            practice_test = None
        else:
            d_id = domains[qid]
            practice_test = f"Practice Test {ch - 8}"

        q = {
            "id": qid,
            "num": src.get("question_number", qid),
            "q": q_zh, "q_en": q_en,
            "a": zh["a"], "b": zh["b"], "c": zh["c"], "d": zh["d"],
            "a_en": src.get("a_en", ""), "b_en": src.get("b_en", ""), "c_en": src.get("c_en", ""), "d_en": src.get("d_en", ""),
            "ans": src["ans"],
            "exp": exp_zh, "exp_en": src.get("exp_en", ""), "detailed_exp": exp_zh,
            "opt_a_exp": "", "opt_b_exp": "", "opt_c_exp": "", "opt_d_exp": "",
            "domain": DOMAIN_NAMES[d_id], "domain_id": d_id,
            "practice_test": practice_test,
            "source_bank": "official-practice-tests-3rd",
            "source_reference": src["source_reference"],
            "source_page": 0,
            "quality_flags": flags,
            "shuffle_safe": not (re.search(r"(all|none|both) of the (above|following)",
                                           " ".join(src.get(f"{k}_en", "") for k in "abcd"), re.I)
                                 or re.search(r"\b(options?|answers?|choices?) [A-D]\b", src.get("exp_en", ""))),
            "is_translated": True if is_rewritten else bool(tr.get("q_zh")),
        }
        
        if str(qid) in figures:
            q["image"] = figures[str(qid)]
            q["quality_flags"].append("figure_attached")
            q["content_status"] = "approved"
        elif qid in figure_missing:
            q["content_status"] = "provisional"
        else:
            q["content_status"] = "approved" if is_rewritten else "approved"
            
        q["quality_flags"].sort()
            
        q.update(scenario_fields)
        q["content_hash"] = digest(q)
        questions.append(q)

    supp_files = [
        (CONTENT / "supplemental_2024_questions.json", "supplemental-2024-outline", ["ai_generated_2024_outline"]),
        (CONTENT / "supplemental_practice_questions.json", "supplemental-ai-practice", ["ai_generated_practice"])
    ]
    for supp_path, source_bank, q_flags in supp_files:
        supp_qs = load(supp_path) if supp_path.exists() else []
        for sq in supp_qs:
            q = {
                "id": sq["id"],
                "num": sq["id"],
                "q": sq["q"], "q_en": sq["q_en"],
                "a": sq["a"], "b": sq["b"], "c": sq["c"], "d": sq["d"],
                "a_en": sq["a_en"], "b_en": sq["b_en"], "c_en": sq["c_en"], "d_en": sq["d_en"],
                "ans": sq["ans"],
                "exp": sq["exp"], "exp_en": sq["exp_en"], "detailed_exp": sq["exp"],
                "opt_a_exp": sq.get("opt_a_exp", ""), "opt_b_exp": sq.get("opt_b_exp", ""), "opt_c_exp": sq.get("opt_c_exp", ""), "opt_d_exp": sq.get("opt_d_exp", ""),
                "domain": DOMAIN_NAMES[sq["domain_id"]], "domain_id": sq["domain_id"],
                "practice_test": None,
                "source_bank": source_bank,
                "source_reference": " ; ".join(sq.get("references", [])),
                "source_page": 0,
                "content_status": "approved",
                "quality_flags": q_flags,
                "shuffle_safe": True,
                "is_translated": True,
            }
            q["content_hash"] = digest(q)
            questions.append(q)

    apply_currency_notes(questions)
    if apply_precision:
        apply_reviews(questions, CONTENT / 'precision_reviews.json', digest)
    apply_translation_fixes(questions, strict=apply_precision)
    return questions, excluded

def apply_translation_fixes(questions, *, strict=True):
    """Apply the ordered translation review after all other editorial layers."""
    if not TRANSLATION_FIXES_FILE.exists():
        return

    by_id = {q["id"]: q for q in questions}
    changed_ids = set()
    errors = []
    for fix in load(TRANSLATION_FIXES_FILE):
        qid, field = fix["id"], fix["field"]
        current, replacement = fix["current"], fix["replacement"]
        q = by_id.get(qid)
        text = q.get(field) if q is not None else None
        hits = text.count(current) if isinstance(text, str) else 0
        if hits != 1:
            if strict:
                errors.append(f"id={qid} field={field} source={fix['source']} hits={hits}")
            continue

        q[field] = text.replace(current, replacement, 1)
        if field == "exp":
            detail = q["detailed_exp"]
            if detail == text:
                q["detailed_exp"] = q[field]
            elif detail.count(current) == 1:
                q["detailed_exp"] = detail.replace(current, replacement, 1)
        changed_ids.add(qid)

    if errors:
        raise SystemExit("Translation fixes failed:\n" + "\n".join(errors))

    for qid in changed_ids:
        q = by_id[qid]
        q["quality_flags"] = sorted(set(q["quality_flags"]) | {"translation_reviewed_2026"})
        q["content_hash"] = digest(q)

def apply_currency_notes(questions):
    """Append the 2024 currency notes (handoff 06) to official and supplemental explanations."""
    if not CURRENCY_FILE.exists():
        return
    notes = {it["id"]: it for it in load(CURRENCY_FILE).get("items", []) if (it.get("note_zh") or "").strip()}
    for q in questions:
        it = notes.get(q["id"])
        if not it:
            continue
        q["exp"] = f"{q['exp']}\n\n{it['note_zh'].strip()}"
        q["detailed_exp"] = f"{q['detailed_exp']}\n\n{it['note_zh'].strip()}"
        q["exp_en"] = f"{q['exp_en']}\n\n{it['note_en'].strip()}"
        q["quality_flags"] = sorted(q["quality_flags"] + ["currency_note_2024"])
        q["content_hash"] = digest(q)

def write_outputs(questions, excluded):
    text = json.dumps(questions, ensure_ascii=False, indent=2)
    STATIC_OUTPUT_FILE.write_text(text, encoding="utf-8")
    if (ROOT / "dist_static").exists():
        (ROOT / "dist_static" / "questions.json").write_text(text, encoding="utf-8")

    domain_counts, status_counts = {}, {"approved": 0, "provisional": 0}
    approved_domains = {str(i): 0 for i in range(1, 9)}
    for q in questions:
        domain_counts[str(q["domain_id"])] = domain_counts.get(str(q["domain_id"]), 0) + 1
        status_counts[q["content_status"]] = status_counts.get(q["content_status"], 0) + 1
        if q["content_status"] == "approved":
            approved_domains[str(q["domain_id"])] += 1
    hashes = [q["content_hash"] for q in questions]
    manifest = {
        "version": hashlib.sha256("".join(sorted(hashes)).encode()).hexdigest()[:16],
        "source_questions": len(questions) + len(excluded),
        "published_questions": len(questions),
        "status_counts": status_counts,
        "excluded_questions": len(excluded),
        "domain_counts": dict(sorted(domain_counts.items())),
        "approved_domains": approved_domains,
        "question_hashes": {str(q["id"]): q["content_hash"] for q in questions},
        "aliases": {},
    }
    mtext = json.dumps(manifest, ensure_ascii=False, indent=2)
    MANIFEST_FILE.write_text(mtext, encoding="utf-8")
    if (ROOT / "dist_static").exists():
        (ROOT / "dist_static" / "bank-manifest.json").write_text(mtext, encoding="utf-8")

    flag_counts = {}
    for q in questions:
        for f in q["quality_flags"]:
            flag_counts[f] = flag_counts.get(f, 0) + 1
    REPORT_FILE.write_text(json.dumps({
        "manifest_version": manifest["version"],
        "published": len(questions), "status_counts": status_counts,
        "domain_counts": manifest["domain_counts"], "flag_counts": flag_counts,
        "excluded": excluded,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    from scripts.static_content_audit import audit
    baseline, _ = build(apply_precision=False)
    review_report = audit(questions, baseline, {**manifest, 'excluded':excluded})
    review_report['notice'] = '比較左側為本輪精確性修訂前版本；出版題本答案不等同現行實務或翻譯已驗證。'
    review_report['precision_reviewed_ids'] = [q['id'] for q in questions if q.get('precision_review')]
    review_text = json.dumps(review_report, ensure_ascii=False, indent=2)
    for directory in [ROOT, ROOT / 'dist_static']:
        if directory.exists():
            (directory / 'review-data.json').write_text(review_text, encoding='utf-8')
    for name in ['review.html','review.js','review.css']:
        if (ROOT/'dist_static').exists(): shutil.copy2(ROOT/name,ROOT/'dist_static'/name)
    print(f"Saved {len(questions)} questions, excluded {len(excluded)}; manifest {manifest['version']}")
    print("Domains:", manifest["domain_counts"], "Status:", status_counts)
    return manifest

def sync_db(questions, excluded):
    if not DB_PATH.exists():
        return
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).isoformat()
    with sqlite3.connect(DB_PATH) as con:
        cur = con.cursor()
        row = cur.execute("SELECT id FROM question_banks WHERE slug = 'official-practice-tests-3rd'").fetchone()
        if not row:
            print("DB: official bank not found, skipped")
            return
        bank_id = row[0]
        updated = 0
        for q in questions:
            cur.execute(
                "UPDATE practice_questions SET prompt=?, prompt_zh=?, option_a=?, option_b=?, option_c=?, option_d=?, "
                "option_a_zh=?, option_b_zh=?, option_c_zh=?, option_d_zh=?, answer_key=?, explanation=?, explanation_zh=?, "
                "source_reference=?, is_disabled=0, updated_at=? WHERE bank_id=? AND question_number=?",
                (q["q_en"], q["q"], q["a_en"], q["b_en"], q["c_en"], q["d_en"], q["a"], q["b"], q["c"], q["d"],
                 q["ans"], q["exp_en"], q["exp"], q["source_reference"], now, bank_id, q["id"]))
            updated += cur.rowcount
        for e in excluded:
            cur.execute("UPDATE practice_questions SET is_disabled=1, needs_review=1, updated_at=? "
                        "WHERE bank_id=? AND question_number=?", (now, bank_id, e["id"]))
        con.commit()
        print(f"DB: {updated} updated, {len(excluded)} disabled")

def build_classic():
    classic_qs = load(CONTENT / "classic_honghu_questions.json")
    for q in classic_qs:
        for k in "abcd":
            q[f"{k}_en"] = ""
        q["practice_test"] = None
        q["source_reference"] = ""
        if "quality_flags" not in q:
            q["quality_flags"] = []
        
        if "domain" in q and "Domain" in q["domain"]:
            match = re.search(r"Domain\s*(\d+)", q["domain"])
            if match:
                q["domain_id"] = int(match.group(1))
            else:
                q["domain_id"] = 1
        else:
            q["domain_id"] = 1
            
        text = q.get("q", "") + " " + " ".join(q.get(k, "") for k in "abcd") + " " + q.get("exp", "")
        if re.search(r"(以上皆是|以上皆非)", text) or re.search(r"([選項答案解答][A-D]\b|[A-D]\s*和\s*[A-D]|[A-D]\s*、\s*[A-D])", text):
            q["shuffle_safe"] = False
        else:
            q["shuffle_safe"] = True
            
        q["content_hash"] = digest(q)
    return classic_qs

def write_classic_outputs(questions):
    static_file = ROOT / "questions-classic.json"
    manifest_file = ROOT / "bank-manifest-classic.json"
    text = json.dumps(questions, ensure_ascii=False, indent=2)
    static_file.write_text(text, encoding="utf-8")
    if (ROOT / "dist_static").exists():
        (ROOT / "dist_static" / "questions-classic.json").write_text(text, encoding="utf-8")

    domain_counts, status_counts = {}, {"approved": 0, "provisional": 0}
    approved_domains = {str(i): 0 for i in range(1, 9)}
    for q in questions:
        domain_counts[str(q["domain_id"])] = domain_counts.get(str(q["domain_id"]), 0) + 1
        status_counts[q["content_status"]] = status_counts.get(q["content_status"], 0) + 1
        if q["content_status"] == "approved":
            approved_domains[str(q["domain_id"])] += 1
    hashes = [q["content_hash"] for q in questions]
    manifest = {
        "version": hashlib.sha256("".join(sorted(hashes)).encode()).hexdigest()[:16],
        "source_questions": len(questions),
        "published_questions": len(questions),
        "status_counts": status_counts,
        "excluded_questions": 0,
        "domain_counts": dict(sorted(domain_counts.items())),
        "approved_domains": approved_domains,
        "question_hashes": {str(q["id"]): q["content_hash"] for q in questions},
        "aliases": {},
    }
    mtext = json.dumps(manifest, ensure_ascii=False, indent=2)
    manifest_file.write_text(mtext, encoding="utf-8")
    if (ROOT / "dist_static").exists():
        (ROOT / "dist_static" / "bank-manifest-classic.json").write_text(mtext, encoding="utf-8")
    print(f"Classic: Saved {len(questions)} questions; manifest {manifest['version']}")

def sync_figures():
    figures = load(FIGURES_FILE) if FIGURES_FILE.exists() else {}
    used_images = set()
    for v in figures.values():
        used_images.add(v)
    
    if not used_images:
        return
        
    dist_figures = ROOT / "dist_static" / "figures"
    dist_figures.mkdir(parents=True, exist_ok=True)
    
    # Actually, we should copy from content/figures (or maybe figures/) to dist_static/figures/
    for img in used_images:
        src = ROOT / img
        dst = ROOT / "dist_static" / img
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.exists():
            shutil.copy2(src, dst)

def update_cache_busting():
    files_to_hash = ['styles.css', 'quiz-core.js', 'script.js', 'review.css', 'review.js']
    hashes = {}
    for fp in files_to_hash:
        full_path = ROOT / fp
        if full_path.exists():
            hashes[fp] = hashlib.sha256(full_path.read_bytes()).hexdigest()[:10]
            dist_path = ROOT / "dist_static" / fp
            if (ROOT / "dist_static").exists():
                shutil.copy2(full_path, dist_path)
        else:
            hashes[fp] = 'unknown'

    for page_name in ['index.html', 'review.html']:
        index_html = ROOT / page_name
        if not index_html.exists():
            continue
        html = index_html.read_text(encoding='utf-8')
        for fp in files_to_hash:
            if hashes[fp] != 'unknown':
                html = re.sub(f'href="{fp}(\\?v=[^"]*)?"', f'href="{fp}?v={hashes[fp]}"', html)
                html = re.sub(f'src="{fp}(\\?v=[^"]*)?"', f'src="{fp}?v={hashes[fp]}"', html)
        index_html.write_text(html, encoding='utf-8')
        if (ROOT / "dist_static").exists():
            (ROOT / "dist_static" / page_name).write_text(html, encoding="utf-8")

def check_mode():
    write_original_outputs(check=True)
    write_reddit_outputs(check=True)
    qs, ex = build()
    c_qs = build_classic()
    
    def check_file(path, expected_content):
        if not path.exists():
            print(f"MISSING: {path.name}")
            return False
        current_content = path.read_text(encoding="utf-8")
        if current_content != expected_content:
            print(f"MISMATCH: {path.name}")
            return False
        return True

    all_match = True
    
    text = json.dumps(qs, ensure_ascii=False, indent=2)
    if not check_file(STATIC_OUTPUT_FILE, text): all_match = False
    
    domain_counts, status_counts = {}, {"approved": 0, "provisional": 0}
    approved_domains = {str(i): 0 for i in range(1, 9)}
    for q in qs:
        domain_counts[str(q["domain_id"])] = domain_counts.get(str(q["domain_id"]), 0) + 1
        status_counts[q["content_status"]] = status_counts.get(q["content_status"], 0) + 1
        if q["content_status"] == "approved":
            approved_domains[str(q["domain_id"])] += 1
    hashes = [q["content_hash"] for q in qs]
    manifest = {
        "version": hashlib.sha256("".join(sorted(hashes)).encode()).hexdigest()[:16],
        "source_questions": len(qs) + len(ex),
        "published_questions": len(qs),
        "status_counts": status_counts,
        "excluded_questions": len(ex),
        "domain_counts": dict(sorted(domain_counts.items())),
        "approved_domains": approved_domains,
        "question_hashes": {str(q["id"]): q["content_hash"] for q in qs},
        "aliases": {},
    }
    mtext = json.dumps(manifest, ensure_ascii=False, indent=2)
    if not check_file(MANIFEST_FILE, mtext): all_match = False

    text_c = json.dumps(c_qs, ensure_ascii=False, indent=2)
    if not check_file(ROOT / "questions-classic.json", text_c): all_match = False
    
    if not all_match:
        sys.exit(1)
    else:
        print("All output files match. (Check mode passed)")
        sys.exit(0)

if __name__ == "__main__":
    if "--check" in sys.argv:
        check_mode()
    else:
        write_original_outputs()
        write_reddit_outputs()
        qs, ex = build()
        write_outputs(qs, ex)
        if '--sync-db' in sys.argv:
            sync_db(qs, ex)
        c_qs = build_classic()
        write_classic_outputs(c_qs)
        sync_figures()
        update_cache_busting()
