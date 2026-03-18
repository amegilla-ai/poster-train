"""
Migration script: adds 'alignment' field (default "center") to every element
in training_data_source.jsonl, preserving all existing fields and order.

Usage:
    python add_alignment_to_jsonl.py
    python add_alignment_to_jsonl.py --file path/to/custom.jsonl
"""

import json
import os
import shutil
import argparse
from datetime import datetime

DEFAULT_ALIGNMENT = "center"
VALID_ALIGNMENTS = {"left", "center", "right"}


def migrate(file_path: str) -> None:
    if not os.path.exists(file_path):
        print(f"❌  File not found: {file_path}")
        return

    # ── Backup ────────────────────────────────────────────────────────────────
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{file_path}.bak_{ts}"
    shutil.copy2(file_path, backup_path)
    print(f"📦  Backup created: {backup_path}")

    records_read = 0
    records_written = 0
    elements_updated = 0
    elements_skipped = 0  # already had alignment

    updated_lines = []

    with open(file_path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError as e:
                print(f"⚠️  Skipping malformed JSON on line {lineno}: {e}")
                updated_lines.append(raw)
                continue

            records_read += 1
            content = record.get("content", {})
            if isinstance(content, str):
                try:
                    content = json.loads(content)
                    record["content"] = content  # replace string with parsed object
                except json.JSONDecodeError as e:
                    print(f"⚠️  Could not parse 'content' field on line {lineno}: {e}")
                    updated_lines.append(json.dumps(record, ensure_ascii=False))
                    records_written += 1
                    continue
            elements = content.get("elements", [])

            for el in elements:
                if "alignment" in el:
                    elements_skipped += 1
                else:
                    el["alignment"] = DEFAULT_ALIGNMENT
                    elements_updated += 1

            updated_lines.append(json.dumps(record, ensure_ascii=False))
            records_written += 1

    with open(file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(updated_lines) + "\n")

    print(f"\n✅  Done.")
    print(f"   Records processed : {records_read}")
    print(f"   Elements updated  : {elements_updated}  (added 'alignment': '{DEFAULT_ALIGNMENT}')")
    print(f"   Elements skipped  : {elements_skipped}  (alignment already present)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Add alignment field to JSONL elements.")
    parser.add_argument(
        "--file",
        default="training_data_source.jsonl",
        help="Path to the JSONL file (default: training_data_source.jsonl)",
    )
    args = parser.parse_args()
    migrate(args.file)
