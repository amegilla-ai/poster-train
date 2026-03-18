"""
Compares a folder of images against training_data_source.jsonl and reports:
  - Images in the folder but missing from the JSONL (not yet extracted)
  - Images in the JSONL but missing from the folder (broken references)

Usage:
    python check_missing.py --folder /path/to/images
    python check_missing.py --folder /path/to/images --file custom.jsonl
    python check_missing.py --folder /path/to/images --ext png jpg jpeg webp
"""

import json
import os
import shutil
import argparse

IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".tiff", ".bmp"}


def check(folder: str, file_path: str, extensions: set) -> None:
    if not os.path.exists(folder):
        print(f"❌  Folder not found: {folder}")
        return
    if not os.path.exists(file_path):
        print(f"❌  JSONL not found: {file_path}")
        return

    # ── Images on disk (recursive) ────────────────────────────────────────────
    # Map filename -> full path (last wins if duplicates across subdirs)
    disk_images = {}
    for root, dirs, files in os.walk(folder):
        for f in files:
            if os.path.splitext(f)[1].lower() in extensions:
                disk_images[f] = os.path.join(root, f)

    # ── Images referenced in JSONL ────────────────────────────────────────────
    jsonl_images = set()
    parse_errors = 0
    with open(file_path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            try:
                record = json.loads(raw)
                img = record.get("image")
                if img:
                    jsonl_images.add(img)
            except json.JSONDecodeError as e:
                print(f"⚠️  Skipping malformed JSON on line {lineno}: {e}")
                parse_errors += 1

    # ── Comparison ────────────────────────────────────────────────────────────
    not_in_jsonl = sorted(disk_images.keys() - jsonl_images)   # on disk, not extracted
    not_on_disk  = sorted(jsonl_images - disk_images.keys())   # in JSONL, file missing

    print(f"\n📁  Folder : {folder}")
    print(f"📄  JSONL  : {file_path}")
    print(f"\n   Images on disk        : {len(disk_images)}")
    print(f"   Images in JSONL       : {len(jsonl_images)}")
    print(f"   Missing from JSONL    : {len(not_in_jsonl)}  (not yet extracted)")
    print(f"   Missing from disk     : {len(not_on_disk)}   (broken JSONL references)")

    if not_in_jsonl:
        print(f"\n🔴  NOT IN JSONL ({len(not_in_jsonl)} images — need extraction):")
        for img in not_in_jsonl:
            print(f"     {disk_images[img]}")

    if not_on_disk:
        print(f"\n🟡  NOT ON DISK ({len(not_on_disk)} references — file missing):")
        for img in not_on_disk:
            print(f"     {img}")

    if not not_in_jsonl and not not_on_disk:
        print("\n✅  Everything matches — no missing images.")

    if parse_errors:
        print(f"\n⚠️  Parse errors: {parse_errors} lines skipped")

    # ── Optionally write missing list to file and move to Extras ──────────────
    if not_in_jsonl:
        out_path = "missing_from_jsonl.txt"
        with open(out_path, "w") as f:
            f.write("\n".join(disk_images[img] for img in not_in_jsonl) + "\n")
        print(f"\n💾  Missing image list saved to: {out_path}")

        extras_dir = os.path.join(folder, "Extras_2")
        os.makedirs(extras_dir, exist_ok=True)
        moved = 0
        skipped = 0
        for img in not_in_jsonl:
            src = disk_images[img]
            dst = os.path.join(extras_dir, img)
            if os.path.exists(dst):
                print(f"⚠️  Skipping (already exists in Extras): {img}")
                skipped += 1
            else:
                shutil.move(src, dst)
                moved += 1
        print(f"\n📦  Moved {moved} images to: {extras_dir}")
        if skipped:
            print(f"    Skipped {skipped} (already existed in Extras)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check which images are missing from the JSONL.")
    parser.add_argument("--folder", required=True, help="Path to the image folder")
    parser.add_argument("--file", default="training_data_source.jsonl", help="Path to JSONL file")
    parser.add_argument("--ext", nargs="+", default=["png", "jpg", "jpeg", "webp"],
                        help="Image extensions to check (default: png jpg jpeg webp)")
    args = parser.parse_args()

    extensions = {"." + e.lstrip(".").lower() for e in args.ext}
    check(args.folder, args.file, extensions)
