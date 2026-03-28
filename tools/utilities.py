"""
utilities.py — JSONL training data utilities
=============================================

A collection of tools for managing and maintaining training_data_source.jsonl.

USAGE
-----
Run any function from the terminal:

    python utilities.py <command> [options]

COMMANDS
--------
    migrate     Add missing 'alignment' field to all elements
    clean       Destringify any JSON-encoded string fields
    dedupe      Remove duplicate records by image filename
    check       Compare image folder against JSONL for missing/broken entries
    combine     Merge multiple JSONL files into one
    add_meta    Add tags to records whose image_path contains a keyword
    change_paths  Bulk replace image_path prefixes

EXAMPLES
--------
    python utilities.py migrate
    python utilities.py migrate --file path/to/custom.jsonl

    python utilities.py clean
    python utilities.py clean --file path/to/custom.jsonl

    python utilities.py dedupe
    python utilities.py dedupe --keep first

    python utilities.py check --folder /path/to/images
    python utilities.py check --folder /path/to/images --file custom.jsonl

    python utilities.py combine
    python utilities.py change_paths
    python utilities.py add_meta
"""

import argparse
import json
import os
import shutil
from datetime import datetime
from pathlib import Path


# ── Constants ─────────────────────────────────────────────────────────────────

DEFAULT_JSONL   = "training_data_source.jsonl"
DEFAULT_KEEP    = "last"
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".tiff", ".bmp"}


# ── Helpers ───────────────────────────────────────────────────────────────────

def _backup(file_path: str) -> str:
    """Create a timestamped backup of a file. Returns the backup path."""
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = f"{file_path}.bak_{ts}"
    shutil.copy2(file_path, backup_path)
    print(f"📦  Backup created: {backup_path}")
    return backup_path


def _load_jsonl(file_path: str) -> list[tuple[int, dict]]:
    """Read a JSONL file, returning (lineno, record) pairs for valid lines."""
    records = []
    with open(file_path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                records.append((lineno, json.loads(raw)))
            except json.JSONDecodeError as e:
                print(f"⚠️  Skipping malformed JSON on line {lineno}: {e}")
    return records


def _write_jsonl(file_path: str, records: list[dict]) -> None:
    """Write a list of records to a JSONL file."""
    with open(file_path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def destringify(value):
    """
    Recursively walk a value and replace any string that is itself valid JSON
    (decoding to a non-string type) with the decoded object.
    """
    if isinstance(value, str):
        stripped = value.strip()
        if stripped and stripped[0] in ('{', '[', '"', 't', 'f', 'n') \
                or (stripped and stripped[0].isdigit()):
            try:
                parsed = json.loads(stripped)
                if not isinstance(parsed, str):
                    return destringify(parsed)
            except (json.JSONDecodeError, ValueError):
                pass
        return value
    elif isinstance(value, dict):
        return {k: destringify(v) for k, v in value.items()}
    elif isinstance(value, list):
        return [destringify(item) for item in value]
    return value


# ── Commands ──────────────────────────────────────────────────────────────────

def migrate(file_path: str = DEFAULT_JSONL) -> None:
    """
    Add a default 'alignment' field ("center") to any element that is missing it.
    Existing alignment values are left unchanged.
    """
    if not os.path.exists(file_path):
        print(f"❌  File not found: {file_path}"); return

    _backup(file_path)
    pairs = _load_jsonl(file_path)
    updated = skipped = 0

    for _, record in pairs:
        for el in record.get("content", {}).get("elements", []):
            if "alignment" not in el:
                el["alignment"] = "center"
                updated += 1
            else:
                skipped += 1

    _write_jsonl(file_path, [r for _, r in pairs])
    print(f"\n✅  Done.")
    print(f"   Elements updated : {updated}  (added 'alignment': 'center')")
    print(f"   Elements skipped : {skipped}  (already had alignment)")


def clean(file_path: str = DEFAULT_JSONL) -> None:
    """
    Destringify any field whose value is a JSON-encoded string.
    Useful when 'content' or other fields were accidentally double-serialised.
    """
    if not os.path.exists(file_path):
        print(f"❌  File not found: {file_path}"); return

    _backup(file_path)
    pairs = _load_jsonl(file_path)
    changed = 0

    cleaned = []
    for _, record in pairs:
        c = destringify(record)
        if c != record:
            changed += 1
        cleaned.append(c)

    _write_jsonl(file_path, cleaned)
    print(f"\n✅  Done.")
    print(f"   Records processed : {len(pairs)}")
    print(f"   Records cleaned   : {changed}")
    print(f"   Records unchanged : {len(pairs) - changed}")


def dedupe(file_path: str = DEFAULT_JSONL, keep: str = DEFAULT_KEEP) -> None:
    """
    Remove duplicate records by image filename.
    keep='last'  keeps the most recent occurrence (default)
    keep='first' keeps the original occurrence
    """
    if not os.path.exists(file_path):
        print(f"❌  File not found: {file_path}"); return

    _backup(file_path)
    pairs = _load_jsonl(file_path)
    seen = {}

    for _, record in pairs:
        key = record.get("image", f"__no_image__")
        if keep == "last" or key not in seen:
            seen[key] = record

    deduped = list(seen.values())
    _write_jsonl(file_path, deduped)
    removed = len(pairs) - len(deduped)
    print(f"\n✅  Done.")
    print(f"   Records before         : {len(pairs)}")
    print(f"   Records after          : {len(deduped)}")
    print(f"   Duplicates removed     : {removed}  (kept '{keep}')")


def check(folder: str, file_path: str = DEFAULT_JSONL,
          extensions: set = IMAGE_EXTENSIONS) -> None:
    """
    Compare a folder of images against the JSONL and report:
      - Images on disk but missing from JSONL (not yet processed)
      - Images in JSONL but missing from disk (broken references)
    Images missing from the JSONL are moved to an Extras_2 subfolder.
    """
    if not os.path.exists(folder):
        print(f"❌  Folder not found: {folder}"); return
    if not os.path.exists(file_path):
        print(f"❌  JSONL not found: {file_path}"); return

    # Build disk map: filename -> full path
    disk_images = {}
    for root, _, files in os.walk(folder):
        for f in files:
            if os.path.splitext(f)[1].lower() in extensions:
                disk_images[f] = os.path.join(root, f)

    # Build JSONL set
    jsonl_images = set()
    for _, record in _load_jsonl(file_path):
        img = record.get("image")
        if img:
            jsonl_images.add(img)

    not_in_jsonl = sorted(disk_images.keys() - jsonl_images)
    not_on_disk  = sorted(jsonl_images - disk_images.keys())

    print(f"\n📁  Folder : {folder}")
    print(f"📄  JSONL  : {file_path}")
    print(f"\n   Images on disk     : {len(disk_images)}")
    print(f"   Images in JSONL    : {len(jsonl_images)}")
    print(f"   Missing from JSONL : {len(not_in_jsonl)}  (not yet extracted)")
    print(f"   Missing from disk  : {len(not_on_disk)}   (broken references)")

    if not_in_jsonl:
        print(f"\n🔴  NOT IN JSONL ({len(not_in_jsonl)}):")
        for img in not_in_jsonl:
            print(f"     {disk_images[img]}")

        out_path = "missing_from_jsonl.txt"
        with open(out_path, "w") as f:
            f.write("\n".join(disk_images[img] for img in not_in_jsonl) + "\n")
        print(f"\n💾  Missing image list saved to: {out_path}")

        extras_dir = os.path.join(folder, "Extras_2")
        os.makedirs(extras_dir, exist_ok=True)
        moved = skipped = 0
        for img in not_in_jsonl:
            src = disk_images[img]
            dst = os.path.join(extras_dir, img)
            if os.path.exists(dst):
                skipped += 1
            else:
                shutil.move(src, dst)
                moved += 1
        print(f"📦  Moved {moved} images to: {extras_dir}")
        if skipped:
            print(f"    Skipped {skipped} (already in Extras_2)")

    if not_on_disk:
        print(f"\n🟡  NOT ON DISK ({len(not_on_disk)}):")
        for img in not_on_disk:
            print(f"     {img}")

    if not not_in_jsonl and not not_on_disk:
        print("\n✅  Everything matches.")


def combine(output_file: str = "combined_data.jsonl",
            input_files: list = None) -> None:
    """
    Merge multiple JSONL files into a single output file.
    Edit input_files below to match your filenames.
    """
    if input_files is None:
        input_files = [
            "training_data.jsonl",
            "training_data_pl_updated.jsonl",
            "training_data_to-add.jsonl",
        ]

    with open(output_file, "w", encoding="utf-8") as fout:
        for path in input_files:
            if not os.path.exists(path):
                print(f"⚠️  Skipping missing file: {path}")
                continue
            with open(path, "r", encoding="utf-8") as fin:
                for line in fin:
                    if line.strip():
                        fout.write(line)
            print(f"   ✓ {path}")

    print(f"\n✅  Combined into: {output_file}")


def add_meta(file_path: str = DEFAULT_JSONL,
             search_word: str = "Oz",
             tags_to_add: list = None) -> None:
    """
    Add tags to any record whose image_path contains search_word.
    Edit search_word and tags_to_add below to match your needs.
    """
    if tags_to_add is None:
        tags_to_add = ["australia", "oz", "aussie"]

    output_file = file_path.replace(".jsonl", "_updated.jsonl")
    matched = 0

    with open(file_path, "r", encoding="utf-8") as fin, \
         open(output_file, "w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError as e:
                print(f"⚠️  Skipping invalid line: {e}")
                continue

            if search_word in record.get("image_path", ""):
                poster_style = record["content"].setdefault("poster_style", {})
                tags = set(poster_style.get("tags", []))
                tags.update(tags_to_add)
                poster_style["tags"] = sorted(tags)
                matched += 1

            fout.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"\n✅  Done. {matched} records updated → {output_file}")


def change_paths(file_path: str = DEFAULT_JSONL,
                 old_prefix: str = "/home/haidij/Projects/old_folder/",
                 new_prefix: str = "/home/haidij/Projects/poster-train/images/") -> None:
    """
    Bulk replace the directory prefix in all image_path fields.
    Edit old_prefix and new_prefix below to match your paths.
    """
    output_file = file_path.replace(".jsonl", "_updated.jsonl")
    updated = 0

    with open(file_path, "r", encoding="utf-8") as fin, \
         open(output_file, "w", encoding="utf-8") as fout:
        for line in fin:
            if not line.strip():
                continue
            try:
                data = json.loads(line)
                if "image_path" in data and old_prefix in data["image_path"]:
                    data["image_path"] = data["image_path"].replace(old_prefix, new_prefix)
                    updated += 1
                fout.write(json.dumps(data, ensure_ascii=False) + "\n")
            except json.JSONDecodeError:
                continue

    print(f"\n✅  Done. {updated} paths updated → {output_file}")


# ── CLI ───────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="JSONL training data utilities",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # migrate
    p = sub.add_parser("migrate", help="Add missing alignment fields to elements")
    p.add_argument("--file", default=DEFAULT_JSONL)

    # clean
    p = sub.add_parser("clean", help="Destringify JSON-encoded string fields")
    p.add_argument("--file", default=DEFAULT_JSONL)

    # dedupe
    p = sub.add_parser("dedupe", help="Remove duplicate records by image filename")
    p.add_argument("--file", default=DEFAULT_JSONL)
    p.add_argument("--keep", choices=["first", "last"], default=DEFAULT_KEEP)

    # check
    p = sub.add_parser("check", help="Compare image folder against JSONL")
    p.add_argument("--folder", required=True)
    p.add_argument("--file", default=DEFAULT_JSONL)

    # combine
    p = sub.add_parser("combine", help="Merge multiple JSONL files into one")
    p.add_argument("--output", default="combined_data.jsonl")

    # add_meta
    p = sub.add_parser("add_meta", help="Add tags to records matching a keyword")
    p.add_argument("--file", default=DEFAULT_JSONL)
    p.add_argument("--word", default="Oz")

    # change_paths
    p = sub.add_parser("change_paths", help="Bulk replace image_path prefixes")
    p.add_argument("--file", default=DEFAULT_JSONL)
    p.add_argument("--old", default="/home/haidij/Projects/old_folder/")
    p.add_argument("--new", default="/home/haidij/Projects/poster-train/images/")

    args = parser.parse_args()

    if args.command == "migrate":
        migrate(args.file)
    elif args.command == "clean":
        clean(args.file)
    elif args.command == "dedupe":
        dedupe(args.file, args.keep)
    elif args.command == "check":
        check(args.folder, args.file)
    elif args.command == "combine":
        combine(args.output)
    elif args.command == "add_meta":
        add_meta(args.file, args.word)
    elif args.command == "change_paths":
        change_paths(args.file, args.old, args.new)
