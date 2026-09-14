"""Extract typography training data from existing poster training records.

For each record in training_data_source.jsonl:
- Loads the poster image
- Sends image + element font_descriptions + style context to VLM
- VLM matches font_descriptions to actual library font names and assigns effects
- Outputs JSONL in the typography prompt/response training format

Run from poster-train root:
    python extract_typography_training.py

Output: data/typography_training_source.jsonl
Resume-safe: skips records already in output file (matched by image filename).
"""

import sys
import json
import base64
import time
import requests
from pathlib import Path
from io import BytesIO
from PIL import Image

# ── Config ──────────────────────────────────────────────────────────────────

SOURCE_JSONL   = Path("data/training_data_source.jsonl")
OUTPUT_JSONL   = Path("data/typography_training_source.jsonl")
FONT_INFO_FILE = Path("/home/haidij/Projects/poster-gen-qwen/fonts/font_info_cache.txt")

# VLM endpoint — llama-server with mmproj loaded
VLM_ENDPOINT   = "http://127.0.0.1:8052/v1/chat/completions"
VLM_MODEL      = "layout"          # layout LoRA for instruction following
VLM_MAX_TOKENS = 3000
VLM_TEMPERATURE = 0.2

MAX_IMAGE_SIZE = 896               # resize before sending
IMAGE_QUALITY  = 85

# ── Font library ─────────────────────────────────────────────────────────────

FONT_LIBRARY = FONT_INFO_FILE.read_text(encoding="utf-8")

# ── Prompt ───────────────────────────────────────────────────────────────────

SYSTEM_PROMPT = "You are a typography expert. Analyse the poster image and assign fonts from the provided library. Output ONLY valid JSON."

USER_PROMPT_TEMPLATE = """Analyse this poster image and assign fonts to each text element.

For each element you are given:
- role (headline/subheading/body/tagline)
- font_description: a description of the font used in the actual poster
- color and bbox (already determined)

Your job: match the font_description to the closest font in the library below, and decide if any text effects are needed for legibility.

## Rules
- `family` MUST be an exact name from the Font library — copy it exactly
- Choose max 2 font families: 1 display (headline/subheading) and 1 body (body/tagline/caption)
- Add outline or shadow to elements where text may be hard to read over the background
- Do not change color, bbox, or any other existing fields

## Font Attributes (optional)
weight: thin|ultralight|light|normal|medium|semibold|bold|ultrabold|heavy
style: normal|italic|oblique
variant: normal|small-caps

## Effects (add when needed for legibility)
- outline: {{"width": 2, "color": [r,g,b,a]}}
- shadow: {{"offset": [3,3], "blur": 4, "color": [0,0,0], "alpha": 0.5}}
- background: {{"color": [r,g,b,a], "padding": 8}}
- gradient: {{"type": "linear", "angle": 90, "stops": [{{"offset": 0, "color": [r,g,b,a]}}, {{"offset": 1, "color": [r,g,b,a]}}]}}

## Poster Context
- Style: {poster_style}
- Font style tags: {font_style_tags}

## Font library
{font_library}

Return valid JSON with ALL element fields preserved, adding font (and optional effects):
```json
{{
  "elements": [
    {{
      "order": 0,
      "text": "preserve original",
      "role": "headline",
      "bbox": [0.1, 0.05, 0.9, 0.2],
      "color": [1.0, 1.0, 1.0, 1.0],
      "font": {{
        "family": "Bebas Neue",
        "reason": "why",
        "weight": "bold"
      }},
      "effects": {{
        "shadow": {{"offset": [2,2], "blur": 4, "color": [0,0,0], "alpha": 0.6}}
      }}
    }}
  ]
}}
```

Elements to assign:
{elements_json}
"""

# ── Helpers ───────────────────────────────────────────────────────────────────

def encode_image(image_path: str) -> str:
    img = Image.open(image_path).convert("RGB")
    scale = min(MAX_IMAGE_SIZE / img.width, MAX_IMAGE_SIZE / img.height, 1.0)
    if scale < 1.0:
        img = img.resize((int(img.width * scale), int(img.height * scale)), Image.Resampling.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=IMAGE_QUALITY)
    return base64.b64encode(buf.getvalue()).decode()


def call_vlm(image_b64: str, user_message: str) -> str:
    payload = {
        "model": VLM_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": [
                {"type": "text", "text": user_message},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
            ]},
        ],
        "temperature": VLM_TEMPERATURE,
        "max_tokens": VLM_MAX_TOKENS,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    resp = requests.post(VLM_ENDPOINT, json=payload, timeout=120)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


def parse_json_response(response: str) -> dict:
    content = response.strip()
    if "```json" in content:
        content = content.split("```json")[1].split("```")[0].strip()
    elif "```" in content:
        content = content.split("```")[1].split("```")[0].strip()
    return json.loads(content)


def build_elements_for_prompt(elements: list, canvas_w: int, canvas_h: int) -> list:
    """Normalise bboxes to 0-1 and strip fields not needed for typography."""
    result = []
    for i, e in enumerate(elements):
        bbox = e.get("bbox", [0, 0, canvas_w, canvas_h])
        norm_bbox = [
            round(bbox[0] / canvas_w, 3),
            round(bbox[1] / canvas_h, 3),
            round(bbox[2] / canvas_w, 3),
            round(bbox[3] / canvas_h, 3),
        ]
        result.append({
            "order": i,
            "text": e.get("text", ""),
            "role": e.get("role", "body"),
            "font_description": e.get("font_description", ""),
            "bbox": norm_bbox,
            "color": e.get("color", [0.0, 0.0, 0.0, 1.0]),
        })
    return result


def build_training_record(record: dict, vlm_response_elements: list) -> dict:
    """Build a training pair: input prompt → target response."""
    content = record["content"]
    ps = content.get("poster_style", {})
    tags = ps.get("tags", [])
    poster_style = ", ".join(tags[:6]) if tags else ""
    font_style_tags = ps.get("typographic_strategy", "")[:200]  # truncate

    canvas_w, canvas_h = record["size"]
    elements = content.get("elements", [])
    typo_elements = build_elements_for_prompt(elements, canvas_w, canvas_h)

    # Build the input prompt (same format as pipeline)
    user_message = USER_PROMPT_TEMPLATE.format(
        poster_style=poster_style,
        font_style_tags=font_style_tags,
        font_library=FONT_LIBRARY,
        elements_json=json.dumps({"elements": typo_elements}, indent=2),
    )

    # Build the target response
    target = json.dumps({"elements": vlm_response_elements}, indent=2)

    return {
        "image": record["image"],
        "image_path": record["image_path"],
        "prompt": user_message,
        "response": target,
        "style_tags": tags,
    }


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    # Load already-processed images to allow resuming
    done = set()
    if OUTPUT_JSONL.exists():
        for line in OUTPUT_JSONL.read_text().splitlines():
            if line.strip():
                try:
                    done.add(json.loads(line)["image"])
                except Exception:
                    pass
    print(f"Already done: {len(done)} records")

    records = []
    for line in SOURCE_JSONL.read_text().splitlines():
        if line.strip():
            records.append(json.loads(line))
    print(f"Total source records: {len(records)}")

    todo = [r for r in records if r["image"] not in done]
    print(f"To process: {len(todo)}")

    out_f = OUTPUT_JSONL.open("a", encoding="utf-8")
    errors = 0

    for i, record in enumerate(todo):
        image_path = record.get("image_path", "")
        if not Path(image_path).exists():
            print(f"[{i+1}/{len(todo)}] SKIP (image not found): {image_path}")
            continue

        print(f"[{i+1}/{len(todo)}] {record['image']} ...", end=" ", flush=True)
        t0 = time.time()

        try:
            image_b64 = encode_image(image_path)

            content = record["content"]
            ps = content.get("poster_style", {})
            tags = ps.get("tags", [])
            poster_style = ", ".join(tags[:6]) if tags else ""
            font_style_tags = ps.get("typographic_strategy", "")[:200]

            canvas_w, canvas_h = record["size"]
            elements = content.get("elements", [])
            typo_elements = build_elements_for_prompt(elements, canvas_w, canvas_h)

            user_message = USER_PROMPT_TEMPLATE.format(
                poster_style=poster_style,
                font_style_tags=font_style_tags,
                font_library=FONT_LIBRARY,
                elements_json=json.dumps({"elements": typo_elements}, indent=2),
            )

            response = call_vlm(image_b64, user_message)
            parsed = parse_json_response(response)
            vlm_elements = parsed.get("elements", [])

            if not vlm_elements:
                print(f"SKIP (no elements in response)")
                errors += 1
                continue

            training_record = build_training_record(record, vlm_elements)
            out_f.write(json.dumps(training_record) + "\n")
            out_f.flush()

            elapsed = time.time() - t0
            print(f"OK ({len(vlm_elements)} elements, {elapsed:.1f}s)")

        except Exception as e:
            print(f"ERROR: {e}")
            errors += 1
            if errors > 10:
                print("Too many errors, stopping.")
                break

    out_f.close()
    print(f"\nDone. Output: {OUTPUT_JSONL}")
    print(f"Errors: {errors}")


if __name__ == "__main__":
    main()
