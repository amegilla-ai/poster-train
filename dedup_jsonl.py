"""
Deduplicates training_data_source.jsonl by image filename.
Keeps the LAST occurrence of each duplicate (most recent extraction).

Usage:
    python dedup_jsonl.py
    python dedup_jsonl.py --file path/to/custom.jsonl --keep first
"""

import json
import os
import shutil
import argparse
from datetime import datetime


def dedup(file_path: str, keep: str = "last") -> None:
    if not os.path.exists(file_path):
        print(f"❌  File not found: {file_path}")
        return

    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{file_path}.bak_{ts}"
    shutil.copy2(file_path, backup_path)
    print(f"📦  Backup created: {backup_path}")

    records = []
    parse_errors = 0

    with open(file_path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                records.append(json.loads(raw))
            except json.JSONDecodeError as e:
                print(f"⚠️  Skipping malformed JSON on line {lineno}: {e}")
                parse_errors += 1

    seen = {}
    for i, record in enumerate(records):
        key = record.get("image", f"__no_image_{i}__")
        if keep == "last":
            seen[key] = record          # overwrite → keeps last
        else:
            if key not in seen:
                seen[key] = record      # skip → keeps first

    deduped = list(seen.values())

    with open(file_path, "w", encoding="utf-8") as f:
        for record in deduped:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    removed = len(records) - len(deduped)
    print(f"\n✅  Done.")
    print(f"   Records before : {len(records)}")
    print(f"   Records after  : {len(deduped)}")
    print(f"   Duplicates removed : {removed}  (kept '{keep}' occurrence)")
    if parse_errors:
        print(f"   ⚠️  Parse errors : {parse_errors}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Deduplicate JSONL by image filename.")
    parser.add_argument("--file", default="training_data_source.jsonl")
    parser.add_argument("--keep", choices=["first", "last"], default="last",
                        help="Which occurrence to keep (default: last)")
    args = parser.parse_args()
    dedup(args.file, args.keep)
