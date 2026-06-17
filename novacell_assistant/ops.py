"""Lightweight content operations for Support Ops (FR-3.2).

A real deployment would expose a console; here we provide the underlying
operations — add, edit, retire FAQ content — that such a console would call.
Because the corpus is re-ingested on every process start, publishing a change is
"edit + restart", which sits comfortably inside the freshness SLA (FR-3.3) for a
reference build.

    python -m novacell_assistant.ops list
    python -m novacell_assistant.ops add  --question "..." --answer "..." --category data
    python -m novacell_assistant.ops retire --id 7
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .config import load_settings


def _read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _write_rows(path: Path, rows: list[dict]) -> None:
    fieldnames = ["id", "question", "answer", "category"]
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k, "") for k in fieldnames})


def add_faq(path: Path, question: str, answer: str, category: str = "general") -> str:
    rows = _read_rows(path)
    next_id = max((int(r["id"]) for r in rows if r.get("id", "").isdigit()), default=0) + 1
    rows.append(
        {"id": str(next_id), "question": question, "answer": answer, "category": category}
    )
    _write_rows(path, rows)
    return str(next_id)


def retire_faq(path: Path, faq_id: str) -> bool:
    rows = _read_rows(path)
    kept = [r for r in rows if r.get("id") != str(faq_id)]
    if len(kept) == len(rows):
        return False
    _write_rows(path, kept)
    return True


def main(argv: list[str] | None = None) -> int:
    settings = load_settings()
    parser = argparse.ArgumentParser(description="Nova Assist content operations (FAQ)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List FAQ entries")

    add_p = sub.add_parser("add", help="Add an FAQ entry")
    add_p.add_argument("--question", required=True)
    add_p.add_argument("--answer", required=True)
    add_p.add_argument("--category", default="general")

    retire_p = sub.add_parser("retire", help="Retire an FAQ entry by id")
    retire_p.add_argument("--id", required=True)

    args = parser.parse_args(argv)
    path = settings.faq_path

    if args.cmd == "list":
        for row in _read_rows(path):
            print(f"[{row.get('id')}] ({row.get('category')}) {row.get('question')}")
    elif args.cmd == "add":
        new_id = add_faq(path, args.question, args.answer, args.category)
        print(f"Added FAQ {new_id}. Restart the assistant to publish (re-index).")
    elif args.cmd == "retire":
        ok = retire_faq(path, args.id)
        print(f"Retired FAQ {args.id}." if ok else f"FAQ {args.id} not found.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
