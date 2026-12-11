"""Read access to the preprocessed corpus (corpus/<doc-id>/...)."""

from __future__ import annotations

import json
import os
from functools import cache
from pathlib import Path


def default_corpus_dir() -> Path:
    env = os.environ.get("MATTER_SPEC_CORPUS")
    if env:
        return Path(env)
    # src/matter_spec_mcp/corpus.py -> repo root/corpus (local deployment,
    # editable install; override with MATTER_SPEC_CORPUS otherwise)
    return Path(__file__).resolve().parents[2] / "corpus"


class Corpus:
    def __init__(self, root: Path | None = None):
        self.root = (root or default_corpus_dir()).resolve()
        manifest = json.loads((self.root / "manifest.json").read_text())
        self.documents = {d["id"]: d for d in manifest["documents"]}

    @property
    def doc_ids(self) -> list[str]:
        return list(self.documents)

    def check_doc(self, document: str) -> None:
        if document not in self.documents:
            raise ValueError(
                f"unknown document {document!r}; available: {', '.join(self.doc_ids)}"
            )

    def pdf_path(self, document: str) -> Path:
        self.check_doc(document)
        return (self.root.parent / self.documents[document]["pdf"]).resolve()

    @cache
    def toc(self, document: str) -> list[dict]:
        self.check_doc(document)
        return json.loads((self.root / document / "toc.json").read_text())["toc"]

    @cache
    def section_index(self, document: str) -> dict[str, dict]:
        """Flatten the toc tree into {section_id: node}; nodes keep 'children'."""
        index: dict[str, dict] = {}

        def walk(node: dict) -> None:
            index[node["section_id"]] = node
            for child in node["children"]:
                walk(child)

        for root_node in self.toc(document):
            walk(root_node)
        return index

    def section_text(self, document: str, section_id: str) -> str:
        self.check_doc(document)
        path = self.root / document / "sections" / f"{section_id}.txt"
        if not path.exists():
            raise ValueError(
                f"unknown section {section_id!r} in document {document}"
            )
        return path.read_text(encoding="utf-8")

    @cache
    def requirements(self, document: str) -> list[dict]:
        self.check_doc(document)
        path = self.root / document / "requirements.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def label_offset(self, document: str) -> int:
        """physical pdf page − printed page label (constant over the body)."""
        first = self.toc(document)[0]
        return first["pdf_page_start"] - int(first["page_label_start"])
