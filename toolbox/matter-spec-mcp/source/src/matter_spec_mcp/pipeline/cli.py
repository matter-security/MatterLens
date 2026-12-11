"""Preprocess one spec PDF into corpus/<doc-id>/ and update the manifest.

Usage: matter-spec-pipeline <pdf> <doc-id> [--corpus-dir corpus]

Outputs (all committed to git, DESIGN §10):
  corpus/<doc-id>/sections/<section_id>.txt
  corpus/<doc-id>/toc.json
  corpus/<doc-id>/requirements.jsonl
  corpus/manifest.json  (entry added/replaced)
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime
import json
import shutil
import sys
from pathlib import Path

from .extract import extract_pages
from .headings import scan_headings, validate_against_outline
from .requirements import extract_requirements
from .sections import build_sections, render_section_text, toc_tree


def run(pdf: Path, doc_id: str, corpus_dir: Path) -> int:
    repo_root = corpus_dir.resolve().parent
    doc = extract_pages(str(pdf))
    print(f"[{doc_id}] {len(doc.pages)} pages extracted")
    if doc.margin_anomalies:
        print(f"[{doc_id}] WARNING: {len(doc.margin_anomalies)} margin anomalies:")
        for a in doc.margin_anomalies[:20]:
            print("   ", a)

    headings = scan_headings(doc)
    check = validate_against_outline(str(pdf), headings)
    print(
        f"[{doc_id}] {len(headings)} headings; outline check: "
        f"{check.matched} matched, {len(check.missing)} missing, "
        f"{len(check.mismatched)} mismatched"
    )
    for m in check.missing + check.mismatched:
        print("    OUTLINE:", m)

    sections = build_sections(doc, headings)
    reqs = extract_requirements(sections)
    print(f"[{doc_id}] {len(sections)} sections, {len(reqs)} requirements")

    out = corpus_dir / doc_id
    if out.exists():
        shutil.rmtree(out)
    sec_dir = out / "sections"
    sec_dir.mkdir(parents=True)
    for sec in sections.values():
        (sec_dir / f"{sec.section_id}.txt").write_text(
            render_section_text(sec), encoding="utf-8"
        )

    pdf_rel = str(pdf.resolve().relative_to(repo_root))
    (out / "toc.json").write_text(
        json.dumps(
            {"document": doc_id, "pdf": pdf_rel, "toc": toc_tree(sections)},
            indent=1,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    with (out / "requirements.jsonl").open("w", encoding="utf-8") as f:
        for r in reqs:
            f.write(json.dumps(dataclasses.asdict(r), ensure_ascii=False) + "\n")

    manifest_path = corpus_dir / "manifest.json"
    manifest = (
        json.loads(manifest_path.read_text()) if manifest_path.exists() else {"documents": []}
    )
    manifest["documents"] = [d for d in manifest["documents"] if d["id"] != doc_id]
    manifest["documents"].append(
        {
            "id": doc_id,
            "pdf": pdf_rel,
            "pdf_pages": len(doc.pages),
            "sections": len(sections),
            "requirements": len(reqs),
            "outline_matched": check.matched,
            "outline_unmatched": len(check.missing) + len(check.mismatched),
            "generated": datetime.date.today().isoformat(),
        }
    )
    manifest["documents"].sort(key=lambda d: [int(x) for x in d["id"].split(".")])
    manifest_path.write_text(
        json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"[{doc_id}] corpus written to {out}")
    return 0


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf", type=Path)
    ap.add_argument("doc_id")
    ap.add_argument("--corpus-dir", type=Path, default=Path("corpus"))
    args = ap.parse_args()
    sys.exit(run(args.pdf, args.doc_id, args.corpus_dir))


if __name__ == "__main__":
    main()
