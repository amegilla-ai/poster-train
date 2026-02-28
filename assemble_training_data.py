"""
assemble_training_data.py

Builds two training JSONL files from:
  1. extracted_data.jsonl   — VLM extraction output (new schema)
  2. descriptions.jsonl     — synthetic input descriptions (from INPUT_GEN_PROMPT)

Outputs:
  lora1_design_training.jsonl  — input → image prompt + typographic strategy + tags
  lora2_layout_training.jsonl  — input + design output → layout elements

Usage:
  python assemble_training_data.py \
    --extracted extracted_data.jsonl \
    --descriptions descriptions.jsonl \
    --out_dir ./training
"""

import json
import argparse
from pathlib import Path


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_jsonl(path: str) -> list[dict]:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def write_jsonl(records: list[dict], path: str):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"  Wrote {len(records)} records → {path}")


def parse_content(raw) -> dict:
    """Parse content field — may be a JSON string or already a dict."""
    if isinstance(raw, dict):
        return raw
    return json.loads(raw)


def build_text_string(elements: list[dict]) -> str:
    """Slash-separated text string from elements in reading order."""
    sorted_els = sorted(elements, key=lambda e: e.get("reading_order", 0))
    return " / ".join(e["text"] for e in sorted_els if e.get("text"))


def build_numbered_text_list(elements: list[dict]) -> list[dict]:
    """Numbered text list as used by the layout LoRA input."""
    sorted_els = sorted(elements, key=lambda e: e.get("reading_order", 0))
    numbered = []
    for i, el in enumerate(sorted_els, 1):
        text = el.get("text", "")
        numbered.append({
            "order": i,
            "role": el.get("role", "body"),
            "text": text,
            "word_count": len(text.split()) if text else 0,
            "chars_count": len(text),
            "lines": text.count("\n") + 1,
        })
    return numbered


def build_lora1_input(
    description: str,
    tags: list[str],
    elements: list[dict],
    canvas: dict,
) -> str:
    """Structured input string for LoRA 1 (design prompt generation)."""
    width = canvas.get("width", 1000)
    height = canvas.get("height", 1500)
    orientation = canvas.get("orientation", "portrait")
    tags_str = ", ".join(tags)
    text_str = build_text_string(elements)

    return (
        f"Style: {tags_str}\n"
        f"Description: {description}\n"
        f"Text: {text_str}\n"
        f"Canvas: {width}x{height}, {orientation}"
    )


def build_lora1_output(content: dict) -> dict:
    """Output dict for LoRA 1 from extracted content."""
    poster_style = content.get("poster_style", {})
    return {
        "final_image_prompt": content.get("image_prompt", ""),
        "typographic_strategy": poster_style.get("typographic_strategy", ""),
        "tags": poster_style.get("tags", []),
    }


def build_lora2_input(
    lora1_output: dict,
    elements: list[dict],
    canvas: dict,
) -> dict:
    """Input dict for LoRA 2 (layout generation)."""
    width = canvas.get("width", 1000)
    height = canvas.get("height", 1500)
    orientation = canvas.get("orientation", "portrait")

    return {
        "canvas_width": width,
        "canvas_height": height,
        "orientation": orientation,
        "design_data": lora1_output,
        "numbered_text_list": build_numbered_text_list(elements),
    }


def build_lora2_output(elements: list[dict]) -> dict:
    """Output dict for LoRA 2 — layout elements only."""
    sorted_els = sorted(elements, key=lambda e: e.get("reading_order", 0))
    output_elements = []
    for i, el in enumerate(sorted_els, 1):
        text = el.get("text", "")
        out = {
            "order": i,
            "text": text,
            "role": el.get("role", "body"),
            "word_count": len(text.split()) if text else 0,
            "chars_count": len(text),
            "lines": text.count("\n") + 1,
            "bbox": el.get("bbox", [50, 50, 950, 950]),
            "layout": el.get("layout", "straight"),
            "rotation": el.get("rotation", 0),
            "color": el.get("color", [0.0, 0.0, 0.0, 1.0]),
            "font_description": el.get("font_description", ""),
        }
        if "curve_strength" in el:
            out["curve_strength"] = el["curve_strength"]
        output_elements.append(out)

    return {"elements": output_elements}


def infer_orientation(width: int, height: int) -> str:
    if width > height:
        return "landscape"
    elif width == height:
        return "square"
    return "portrait"


# ---------------------------------------------------------------------------
# Main assembly
# ---------------------------------------------------------------------------

def assemble(extracted_path: str, descriptions_path: str, out_dir: str):
    print("Loading extracted data...")
    extracted = load_jsonl(extracted_path)

    print("Loading descriptions...")
    descriptions = load_jsonl(descriptions_path)

    # Index descriptions by image filename
    desc_index = {
        d["image"]: d["inputs"]
        for d in descriptions
        if "image" in d and "inputs" in d
    }

    lora1_records = []
    lora2_records = []
    skipped = 0

    for record in extracted:
        image = record.get("image", "")
        size = record.get("size", [1000, 1500])
        width, height = size[0], size[1]
        orientation = infer_orientation(width, height)
        canvas = {"width": width, "height": height, "orientation": orientation}

        # Parse content
        try:
            content = parse_content(record.get("content", {}))
        except (json.JSONDecodeError, TypeError) as e:
            print(f"  SKIP {image} — content parse error: {e}")
            skipped += 1
            continue

        poster_style = content.get("poster_style", {})
        elements = content.get("elements", [])
        tags = poster_style.get("tags", [])
        subject = poster_style.get("subject", "")

        if not tags or not elements or not content.get("image_prompt"):
            print(f"  SKIP {image} — missing tags, elements, or image_prompt")
            skipped += 1
            continue

        # Get description variations — fall back to subject if not yet generated
        input_descriptions = desc_index.get(image)
        if not input_descriptions:
            print(f"  WARN {image} — no generated descriptions, using subject as fallback")
            input_descriptions = [subject] if subject else []

        if not input_descriptions:
            print(f"  SKIP {image} — no descriptions available")
            skipped += 1
            continue

        # Build shared outputs
        lora1_out = build_lora1_output(content)
        lora2_out = build_lora2_output(elements)

        # One training pair per description variation
        for desc in input_descriptions:
            lora1_records.append({
                "image": image,
                "input": build_lora1_input(desc, tags, elements, canvas),
                "output": lora1_out,
            })
            lora2_records.append({
                "image": image,
                "input": build_lora2_input(lora1_out, elements, canvas),
                "output": lora2_out,
            })

    print(f"\nAssembly complete — {skipped} records skipped")
    print(f"  LoRA 1: {len(lora1_records)} training pairs")
    print(f"  LoRA 2: {len(lora2_records)} training pairs")

    write_jsonl(lora1_records, f"{out_dir}/lora1_design_training.jsonl")
    write_jsonl(lora2_records, f"{out_dir}/lora2_layout_training.jsonl")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Assemble LoRA training data from extracted poster JSON"
    )
    parser.add_argument("--extracted", required=True, help="Path to extracted_data.jsonl")
    parser.add_argument("--descriptions", required=True, help="Path to descriptions.jsonl")
    parser.add_argument("--out_dir", default="./training", help="Output directory")
    args = parser.parse_args()

    assemble(args.extracted, args.descriptions, args.out_dir)
