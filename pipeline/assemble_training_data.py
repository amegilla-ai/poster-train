"""
assemble_training_data.py

Builds two training JSONL files from:
  1. training_data_source.jsonl — VLM extraction output
  2. descriptions.jsonl         — synthetic input descriptions
  3. converted_prompts.jsonl    — SDXL-formatted image prompts (optional)
  4. palettes.jsonl             — extracted color palettes (optional)

Outputs match the exact JSON structures the poster-gen pipeline sends to and
expects back from each LoRA at inference time:

  lora1_design_training.jsonl  — DesignPredictor.predict_design() pairs
  lora2_layout_training.jsonl  — LayoutPredictor.predict_layout() pairs

Usage:
  python assemble_training_data.py \\
    --extracted training_data_source.jsonl \\
    --descriptions descriptions.jsonl \\
    --prompts converted_prompts.jsonl \\
    --palettes palettes.jsonl \\
    --out_dir ./training
"""

import json
import argparse
from pathlib import Path


# ---------------------------------------------------------------------------
# IO
# ---------------------------------------------------------------------------

def load_jsonl(path: str) -> list[dict]:
    records = []
    p = Path(path)
    if not p.exists():
        return records
    with open(p, "r", encoding="utf-8") as f:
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
    return raw if isinstance(raw, dict) else json.loads(raw)


def infer_orientation(w: int, h: int) -> str:
    if w > h: return "landscape"
    if w == h: return "square"
    return "portrait"


# ---------------------------------------------------------------------------
# font_size_ratio — uses bbox, role, word count, line count
# ---------------------------------------------------------------------------

_RATIO = {
    "headline": (0.55, 0.80), "subheading": (0.40, 0.60),
    "tagline": (0.30, 0.50), "body": (0.25, 0.45),
}
_RATIO_DEFAULT = (0.20, 0.35)


def _font_size_ratio(bbox: list, role: str, word_count: int, lines: int) -> float:
    lo, hi = _RATIO.get(role, _RATIO_DEFAULT)
    if len(bbox) != 4:
        return round((lo + hi) / 2, 2)

    box_h = bbox[3] - bbox[1]
    box_w = bbox[2] - bbox[0]

    # Base ratio from box height relative to canvas
    height_factor = min(max(box_h / 1000.0, 0.0), 1.0)
    ratio = lo + height_factor * (hi - lo)

    # Penalise for more text — more words/lines need smaller font to fit
    if lines > 1:
        ratio *= max(0.6, 1.0 - (lines - 1) * 0.12)
    if word_count > 4 and box_w > 0:
        density = word_count / (box_w / 1000.0)  # words per unit width
        if density > 8:
            ratio *= 0.75
        elif density > 5:
            ratio *= 0.85

    return round(min(max(ratio, lo), hi), 2)


# ---------------------------------------------------------------------------
# Typography summary (mirrors Pipeline._summarize_typography exactly)
# ---------------------------------------------------------------------------

def _summarize_typography(elements: list[dict], tags: list[str] = None) -> str:
    _desc = {"headline": "dominant display text", "subheading": "secondary display text",
             "body": "supporting information text", "tagline": "closing call-to-action text"}
    parts = []
    for el in sorted(elements, key=lambda e: e.get("reading_order", 0)):
        role = el.get("role", "text")
        text = el.get("text", "")
        parts.append(
            f"{_desc.get(role, role)} ({role}): "
            f"{len(text.split()) if text else 0} words, "
            f"{text.count(chr(10)) + 1} line(s), "
            f"~{len(text)} chars"
        )
    result = "Layout contains: " + "; ".join(parts) + "."
    if tags:
        tag_str = " ".join(t.lower() for t in tags)
        for kws, tone in [
            (["gothic", "dark", "horror"], "gothic dark"),
            (["playful", "fun", "children"], "playful, approachable"),
            (["elegant", "luxury", "premium"], "elegant, refined"),
            (["bold", "strong", "power"], "bold, impactful"),
        ]:
            if any(k in tag_str for k in kws):
                result += f" Typographic tone: {tone}."
                break
    return result


# ---------------------------------------------------------------------------
# LoRA 1 — Design (matches _build_sanitized_design_input → predict_design)
# ---------------------------------------------------------------------------

def _lora1_input(desc: dict | str, poster_style: dict, elements: list[dict], canvas: dict) -> dict:
    tags = poster_style.get("tags", [])
    if isinstance(desc, dict):
        user_subject = desc.get("user_subject", "")
        design_brief = desc.get("design_brief", "")
    else:
        # Legacy: plain string description, no design_brief available
        user_subject = desc
        design_brief = ""

    return {
        "canvas_width": canvas["width"],
        "canvas_height": canvas["height"],
        "orientation": canvas["orientation"],
        "user_subject": user_subject,
        "design_brief": design_brief,
        "typography_requirements": _summarize_typography(elements, tags),
    }


_META_TAGS = {"image_dominant", "limited_colour", "warm_palette",
              "female_figure", "male_figure", "animal_subject", "urban_scene"}


def _font_style_description(elements: list[dict]) -> str:
    """Build a typographic description from the top elements' font_description fields."""
    sorted_els = sorted(elements, key=lambda e: e.get("reading_order", 0))
    descs = []
    for el in sorted_els[:2]:
        fd = el.get("font_description", "").strip().rstrip(".")
        if fd:
            descs.append(fd)
    return "; ".join(descs) if descs else ""


def _lora1_output(image_prompt: str, tags: list[str], elements: list[dict],
                  palette: dict | None) -> dict:
    out = {
        "final_image_prompt": image_prompt,
        "style_tags": [t for t in tags if t not in _META_TAGS][:5],
        "font_style_tags": _font_style_description(elements),
    }
    if palette:
        out["palette"] = palette
    return out


# ---------------------------------------------------------------------------
# LoRA 2 — Layout (matches predict_layout input → output)
# ---------------------------------------------------------------------------

def _lora2_input(canvas: dict, design_out: dict, elements: list[dict]) -> dict:
    numbered = []
    for i, el in enumerate(sorted(elements, key=lambda e: e.get("reading_order", 0))):
        text = el.get("text", "")
        numbered.append({
            "order": i,
            "role": el.get("role", "body"),
            "word_count": len(text.split()) if text else 0,
            "chars_count": len(text),
            "lines": text.count("\n") + 1,
        })
    # Strip final_image_prompt — layout doesn't need it and it hurts generalisation
    design_context = {k: v for k, v in design_out.items() if k != "final_image_prompt"}
    total_words = sum(e["word_count"] for e in numbered)
    total_lines = sum(e["lines"] for e in numbered)
    total_chars = sum(e["chars_count"] for e in numbered)
    return {
        "canvas": {"width": canvas["width"], "height": canvas["height"]},
        "design": design_context,
        "total_words": total_words,
        "total_lines": total_lines,
        "total_chars": total_chars,
        "elements": numbered,
    }


def _lora2_output(elements: list[dict]) -> dict:
    out = []
    for i, el in enumerate(sorted(elements, key=lambda e: e.get("reading_order", 0))):
        text = el.get("text", "")
        role = el.get("role", "body")
        bbox = el.get("bbox", [50, 50, 950, 950])
        word_count = len(text.split()) if text else 0
        lines = text.count("\n") + 1
        entry = {
            "order": i,
            "role": role,
            "word_count": word_count,
            "chars_count": len(text),
            "lines": lines,
            "bbox": bbox,
            "layout": el.get("layout", "straight"),
            "rotation": el.get("rotation", 0),
            "alignment": el.get("alignment", "left"),
            "font_size_ratio": _font_size_ratio(bbox, role, word_count, lines),
            "color": [round(c, 2) for c in el.get("color", [0.0, 0.0, 0.0, 1.0])],
        }
        cs = el.get("curve_strength")
        if cs:
            entry["curve_strength"] = cs
        out.append(entry)
    return {"elements": out}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def assemble(extracted_path: str, descriptions_path: str, out_dir: str,
             prompts_path: str = None, palettes_path: str = None):
    print("Loading extracted data...")
    extracted = load_jsonl(extracted_path)

    print("Loading descriptions...")
    descriptions = load_jsonl(descriptions_path)
    desc_index = {d["image"]: d["inputs"] for d in descriptions if "image" in d and "inputs" in d}

    # Optional: SDXL-converted prompts
    prompt_index = {}
    if prompts_path:
        print("Loading converted prompts...")
        for rec in load_jsonl(prompts_path):
            if "image" in rec and "flux_prompt" in rec:
                prompt_index[rec["image"]] = rec["flux_prompt"]
            elif "image" in rec and "sdxl_prompt" in rec:
                prompt_index[rec["image"]] = rec["sdxl_prompt"]
        print(f"  {len(prompt_index)} converted prompts loaded")

    # Optional: extracted palettes
    palette_index = {}
    if palettes_path:
        print("Loading palettes...")
        for rec in load_jsonl(palettes_path):
            if "image" in rec and "palette" in rec:
                palette_index[rec["image"]] = rec["palette"]
        print(f"  {len(palette_index)} palettes loaded")

    lora1_records, lora2_records, skipped = [], [], 0

    for record in extracted:
        image = record.get("image", "")
        size = record.get("size", [1000, 1500])
        w, h = size[0], size[1]
        canvas = {"width": w, "height": h, "orientation": infer_orientation(w, h)}

        try:
            content = parse_content(record.get("content", {}))
        except (json.JSONDecodeError, TypeError) as e:
            print(f"  SKIP {image} — parse error: {e}")
            skipped += 1
            continue

        poster_style = content.get("poster_style", {})
        elements = content.get("elements", [])
        tags = poster_style.get("tags", [])
        subject = poster_style.get("subject", "")

        if not tags or not elements or not content.get("image_prompt"):
            print(f"  SKIP {image} — missing tags/elements/image_prompt")
            skipped += 1
            continue

        descs = desc_index.get(image, [subject] if subject else [])
        if not descs:
            print(f"  SKIP {image} — no descriptions")
            skipped += 1
            continue

        # Use converted SDXL prompt if available, otherwise fall back to extracted
        image_prompt = prompt_index.get(image, content.get("image_prompt", ""))
        palette = palette_index.get(image)

        l1_out = _lora1_output(image_prompt, tags, elements, palette)
        l2_out = _lora2_output(elements)

        for desc in descs:
            lora1_records.append({
                "image": image,
                "input": _lora1_input(desc, poster_style, elements, canvas),
                "output": l1_out,
            })
            lora2_records.append({
                "image": image,
                "input": _lora2_input(canvas, l1_out, elements),
                "output": l2_out,
            })

    print(f"\nDone — {skipped} skipped")
    print(f"  LoRA 1: {len(lora1_records)} pairs")
    print(f"  LoRA 2: {len(lora2_records)} pairs")

    write_jsonl(lora1_records, f"{out_dir}/lora1_design_training.jsonl")
    write_jsonl(lora2_records, f"{out_dir}/lora2_layout_training.jsonl")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Assemble LoRA training data")
    parser.add_argument("--extracted", default="../data/training_data_source.jsonl", help="Path to training_data_source.jsonl")
    parser.add_argument("--descriptions", default="../data/descriptions.jsonl", help="Path to descriptions.jsonl")
    parser.add_argument("--prompts", default="../data/converted_prompts.jsonl", help="Path to converted_prompts.jsonl (optional)")
    parser.add_argument("--palettes", default="../data/palettes.jsonl", help="Path to palettes.jsonl (optional)")
    parser.add_argument("--out_dir", default="../training", help="Output directory")
    args = parser.parse_args()
    assemble(args.extracted, args.descriptions, args.out_dir, args.prompts, args.palettes)
