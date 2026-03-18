"""
Cleans a JSONL file by destringifying any field whose value is a JSON-encoded
string (i.e. a string that parses to a dict, list, or other JSON type).

Walks every top-level field of every record. If a value is a string that
successfully parses as JSON and yields a non-string type, it is replaced with
the parsed object. Recurses into dicts and lists.

Usage:
    python clean_jsonl.py
    python clean_jsonl.py --file path/to/custom.jsonl
"""

import json
import os
import shutil
import argparse
from datetime import datetime


def destringify(value):
    """
    Recursively walk a value and replace any string that is itself valid JSON
    (and decodes to a non-string) with the decoded object.
    """
    if isinstance(value, str):
        stripped = value.strip()
        if stripped and stripped[0] in ('{', '[', '"', 't', 'f', 'n') or (stripped and stripped[0].isdigit()):
            try:
                parsed = json.loads(stripped)
                if not isinstance(parsed, str):          # avoid infinite loop on plain strings
                    return destringify(parsed)           # recurse in case of nested stringification
            except (json.JSONDecodeError, ValueError):
                pass
        return value
    elif isinstance(value, dict):
        return {k: destringify(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [destringify(item) for item in value]
    else:
        return value


def clean(file_path: str) -> None:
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
    records_changed = 0
    parse_errors = 0

    output_lines = []

    with open(file_path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                record = json.loads(raw)
            except json.JSONDecodeError as e:
                print(f"⚠️  Skipping malformed JSON on line {lineno}: {e}")
                output_lines.append(raw)
                parse_errors += 1
                continue

            records_read += 1
            cleaned = destringify(record)

            if cleaned != record:
                records_changed += 1

            output_lines.append(json.dumps(cleaned, ensure_ascii=False))
            records_written += 1

    with open(file_path, "w", encoding="utf-8") as f:
        f.write("\n".join(output_lines) + "\n")

    print(f"\n✅  Done.")
    print(f"   Records processed : {records_read}")
    print(f"   Records cleaned   : {records_changed}  (had stringified fields)")
    print(f"   Records unchanged : {records_read - records_changed}")
    if parse_errors:
        print(f"   ⚠️  Parse errors   : {parse_errors}  (lines skipped — check manually)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Destringify all JSON string fields in a JSONL file.")
    parser.add_argument(
        "--file",
        default="training_data_source.jsonl",
        help="Path to the JSONL file (default: training_data_source.jsonl)",
    )
    args = parser.parse_args()
    clean(args.file)
