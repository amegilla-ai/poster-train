"""
assemble_lora3_vlm.py

Builds training data for LoRA 3 — VLM color/bbox analysis (stage 4).

Input to model:  poster image + {canvas, palette, elements (role/counts/bbox)}
Output from model: {elements: [{order, bbox, color}]}

Usage:
  cd pipeline && python assemble_lora3_vlm.py
  cd pipeline && python assemble_lora3_vlm.py --extracted ../data/training_data_source.jsonl --out ../training/lora3_vlm_training.jsonl
"""

import json
import argparse
from pathlib import Path


def load_jsonl(path: str) -> list[dict]:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def parse_content(raw) -> dict:
    return raw if isinstance(raw, dict) else json.loads(raw)


def build_lora3_record(record: dict, palette_index: dict) -> dict | None:
    image_path = record.get("image_path", "")
    image = record.get("image", "")
    size = record.get("size", [1000, 1500])
    w, h = size[0], size[1]

    if not image_path or not Path(image_path).exists():
        return None

    try:
        content = parse_content(record.get("content", {}))
    except (json.JSONDecodeError, TypeError):
        return None

    elements = content.get("elements", [])
    if not elements:
        return None

    palette = palette_index.get(image)

    # Build input elements — role/counts/bbox, no text
    input_elements = []
    for i, el in enumerate(sorted(elements, key=lambda e: e.get("reading_order", 0))):
        text = el.get("text", "")
        input_elements.append({
            "order": i,
            "role": el.get("role", "body"),
            "word_count": len(text.split()) if text else 0,
            "chars_count": len(text),
            "lines": text.count("\n") + 1,
            "bbox": el.get("bbox", [50, 50, 950, 950]),
        })

    inp = {
        "canvas": {"width": w, "height": h},
        "elements": input_elements,
    }
    if palette:
        inp["palette"] = palette

    # Build output elements — order, bbox, color only
    output_elements = []
    for i, el in enumerate(sorted(elements, key=lambda e: e.get("reading_order", 0))):
        output_elements.append({
            "order": i,
            "bbox": el.get("bbox", [50, 50, 950, 950]),
            "color": [round(c, 2) for c in el.get("color", [0.0, 0.0, 0.0, 1.0])],
        })

    return {
        "image_path": image_path,
        "input": inp,
        "output": {"elements": output_elements},
    }


def assemble(extracted_path: str, palettes_path: str, out_path: str):
    print("Loading extracted data...")
    extracted = load_jsonl(extracted_path)
    print(f"  {len(extracted)} records")

    palette_index = {}
    if palettes_path and Path(palettes_path).exists():
        print("Loading palettes...")
        for rec in load_jsonl(palettes_path):
            if "image" in rec and "palette" in rec:
                palette_index[rec["image"]] = rec["palette"]
        print(f"  {len(palette_index)} palettes loaded")

    records, skipped = [], 0
    for record in extracted:
        result = build_lora3_record(record, palette_index)
        if result is None:
            skipped += 1
            continue
        records.append(result)

    print(f"\nDone — {skipped} skipped, {len(records)} records")

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        for rec in records:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"Wrote → {out_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--extracted", default="../data/training_data_source.jsonl")
    parser.add_argument("--palettes", default="../data/palettes.jsonl")
    parser.add_argument("--out", default="../training/lora3_vlm_training.jsonl")
    args = parser.parse_args()
    assemble(args.extracted, args.palettes, args.out)
