from __future__ import annotations

import csv
import io
import json
import sys
import zipfile
from datetime import UTC, datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import get_session, init_db
from app.domain_map import classify_term
from app.models import Source, Term

DATABASE_URL = f"sqlite:///{ROOT / 'data' / 'cissp.db'}"
USER_AGENT = "Mozilla/5.0 (compatible; CISSPPracticeHub/1.0; +https://localhost)"

NIST_EXPORT_URL = "https://csrc.nist.gov/csrc/media/glossary/glossary-export.zip"
NICCS_EXPORT_URL = "https://niccs.cisa.gov/rest/vocab/export-csv"


def upsert_source(db, *, slug: str, name: str, base_url: str, license_note: str, citation_note: str) -> Source:
    source = db.query(Source).filter_by(slug=slug).one_or_none()
    if source is None:
        source = Source(
            slug=slug,
            name=name,
            base_url=base_url,
            license_note=license_note,
            citation_note=citation_note,
        )
        db.add(source)
        db.flush()
        return source

    source.name = name
    source.base_url = base_url
    source.license_note = license_note
    source.citation_note = citation_note
    source.imported_at = datetime.now(UTC).replace(tzinfo=None)
    db.flush()
    return source


def fetch_bytes(url: str) -> bytes:
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
    response.raise_for_status()
    return response.content


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    return " ".join(value.replace("\r", " ").replace("\n", " ").split())


def import_nist(db) -> int:
    source = upsert_source(
        db,
        slug="nist-glossary",
        name="NIST CSRC Glossary",
        base_url="https://csrc.nist.gov/glossary",
        license_note=(
            "NIST 公開資料一般在美國境內不受著作權保護，且允許建立衍生作品；"
            "本系統保留來源與修改脈絡。"
        ),
        citation_note="Source export: glossary-export.zip from csrc.nist.gov.",
    )

    payload = fetch_bytes(NIST_EXPORT_URL)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        data = json.loads(archive.read("glossary-export.json"))

    existing_records = {
        (record.term, record.authority): record
        for record in db.query(Term).filter_by(source_id=source.id).all()
    }
    imported = 0
    for item in data.get("parentTerms", []):
        term_name = clean_text(item.get("term"))
        if not term_name:
            continue

        for definition in item.get("definitions") or []:
            text = clean_text(definition.get("text"))
            if not text:
                continue
            authorities = [clean_text(source_item.get("text")) for source_item in definition.get("sources", [])]
            authority = "; ".join([entry for entry in authorities if entry])

            record = existing_records.get((term_name, authority))
            if record is None:
                record = Term(
                    source_id=source.id,
                    term=term_name,
                    definition=text,
                    authority=authority,
                    source_url=clean_text(item.get("link")),
                    domain_slug=classify_term(term_name, text),
                )
                db.add(record)
                existing_records[(term_name, authority)] = record
                imported += 1
            else:
                record.definition = text
                record.authority = authority
                record.source_url = clean_text(item.get("link"))
                record.domain_slug = classify_term(term_name, text)
    db.commit()
    return imported


def import_niccs(db) -> int:
    source = upsert_source(
        db,
        slug="niccs-vocabulary",
        name="NICCS / CISA Vocabulary",
        base_url="https://niccs.cisa.gov/about-niccs/cybersecurity-glossary",
        license_note="採用 CISA 相關公開詞彙頁匯出資料，作為學習型詞彙庫使用，並保留原始出處。",
        citation_note="Source export: CSV from niccs.cisa.gov/rest/vocab/export-csv.",
    )

    payload = fetch_bytes(NICCS_EXPORT_URL).decode("utf-8", "ignore")
    reader = csv.DictReader(io.StringIO(payload))
    existing_records = {
        (record.term, record.authority): record
        for record in db.query(Term).filter_by(source_id=source.id).all()
    }
    imported = 0

    for row in reader:
        term_name = clean_text(row.get("Term"))
        definition = clean_text(row.get("Definition") or row.get("field_definition"))
        extended_definition = clean_text(row.get("Extended Definition") or row.get("field_extended_definition"))
        if not term_name or not (definition or extended_definition):
            continue

        authority = clean_text(row.get("From") or row.get("field_from"))
        acronym_expansion = clean_text(row.get("Acronym Expansion") or row.get("field_acronym_expansion"))
        synonyms = clean_text(row.get("Synonym(s)") or row.get("field_synonym_s_"))
        related_terms = clean_text(row.get("Related Term(s)") or row.get("field_related_term_s_"))
        primary_definition = definition or extended_definition

        record = existing_records.get((term_name, authority))
        if record is None:
            record = Term(
                source_id=source.id,
                term=term_name,
                acronym_expansion=acronym_expansion,
                definition=primary_definition,
                extended_definition=extended_definition if definition else "",
                synonyms=synonyms,
                related_terms=related_terms,
                authority=authority,
                source_url="https://niccs.cisa.gov/about-niccs/cybersecurity-glossary",
                domain_slug=classify_term(term_name, f"{primary_definition} {extended_definition}"),
            )
            db.add(record)
            existing_records[(term_name, authority)] = record
            imported += 1
        else:
            record.acronym_expansion = acronym_expansion
            record.definition = primary_definition
            record.extended_definition = extended_definition if definition else ""
            record.synonyms = synonyms
            record.related_terms = related_terms
            record.authority = authority
            record.domain_slug = classify_term(term_name, f"{primary_definition} {extended_definition}")
    db.commit()
    return imported


def main() -> None:
    (ROOT / "data").mkdir(exist_ok=True)
    init_db(DATABASE_URL)
    db = get_session()
    try:
        nist_count = import_nist(db)
        niccs_count = import_niccs(db)
        total_terms = db.query(Term).count()
    finally:
        db.close()

    print(f"NIST imported or updated: {nist_count}")
    print(f"NICCS imported or updated: {niccs_count}")
    print(f"Total terms in database: {total_terms}")


if __name__ == "__main__":
    main()
