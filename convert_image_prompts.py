"""
convert_image_prompts.py

Converts extracted poster descriptions (image_prompt) into SDXL-optimised
generation prompts following the rules in 1_design_prompt.txt.

Reads training_data_source.jsonl, calls a local LLM to rewrite each
image_prompt, and writes the results to converted_prompts.jsonl.

The assembler can then use the converted prompts instead of the raw
extracted descriptions.

Usage:
  python convert_image_prompts.py \\
    --input training_data_source.jsonl \\
    --output converted_prompts.jsonl \\
    --api_url http://localhost:8000/v1/chat/completions \\
    --model QuantTrio/Qwen3-VL-32B-Instruct-AWQ
"""

import json
import time
import argparse
import requests
from pathlib import Path


CONVERT_PROMPT = """You are rewriting a poster description into an SDXL image generation prompt.

ORIGINAL DESCRIPTION:
{description}

POSTER TAGS: {tags}

Rewrite this into a single flowing paragraph (180–220 words, no line breaks) optimised for Stable Diffusion XL. Follow this internal order exactly:

[1] STYLE ANCHOR (first 3–5 tokens): Name the exact art movement, print process, and era. e.g. "Art Nouveau lithograph poster, flowing organic linework, warm aged cream paper stock, belle époque illustration —"

[2] SUBJECT: Describe figures, objects, scene elements with exact visual characteristics. No brand names, no text content, no typography references.

[3] COMPOSITION (longest section): Spatial arrangement using concrete directional language. Describe tonal contrast zones, negative space location and function. Use terms like "strong vertical thrust", "weighted to one side", "bleeding off left edge".

[4] LIGHTING & MOOD: Light source, quality, shadow behavior tied to the tonal zones.

[5] DETAILS: Era-specific surface textures, color reduction, print artifacts, halftone grain, decorative motifs authentic to the named style.

HARD RULES:
- MUST NOT reference text, words, typography, fonts, signs, labels, lettering, titles, or any written language
- MUST NOT name brands, titles, or proper nouns from the description
- MUST NOT use: "dynamic composition", "vibrant colors", "stunning", "beautiful", "eye-catching"
- MUST begin with style/medium/process descriptors
- MUST end with: ", masterwork poster, rich ink coverage, sharp tonal separation"
- One paragraph, single line, no line breaks

Return ONLY the rewritten prompt text. No JSON. No markdown. No explanation."""


def load_jsonl(path: str) -> list[dict]:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def load_existing(path: str) -> set[str]:
    done = set()
    p = Path(path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    done.add(json.loads(line)["image"])
                except (json.JSONDecodeError, KeyError):
                    pass
    return done


def parse_content(raw) -> dict:
    return raw if isinstance(raw, dict) else json.loads(raw)


def call_llm(prompt: str, api_url: str, model: str, max_retries: int = 3) -> str | None:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.7,
        "max_tokens": 600,
        "presence_penalty": 1.5,
    }
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(api_url, json=payload, timeout=120)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            # Strip any markdown fencing
            if text.startswith("```"):
                text = text.split("```")[1]
                if text.startswith("text"):
                    text = text[4:]
                text = text.strip()
            return text
        except (requests.RequestException, KeyError) as e:
            print(f"    attempt {attempt}/{max_retries}: {e}")
            if attempt < max_retries:
                time.sleep(5)
    return None


def convert(input_path: str, output_path: str, api_url: str, model: str, delay: float = 0.5):
    records = load_jsonl(input_path)
    already_done = load_existing(output_path)
    if already_done:
        print(f"Resuming — {len(already_done)} already done")

    out_file = open(output_path, "a", encoding="utf-8")
    success, failed = 0, 0

    for i, record in enumerate(records, 1):
        image = record.get("image", f"unknown_{i}")
        if image in already_done:
            continue

        try:
            content = parse_content(record.get("content", {}))
        except (json.JSONDecodeError, TypeError):
            failed += 1
            continue

        description = content.get("image_prompt", "")
        tags = content.get("poster_style", {}).get("tags", [])
        if not description:
            failed += 1
            continue

        prompt = CONVERT_PROMPT.format(description=description, tags=", ".join(tags))
        print(f"  [{i}/{len(records)}] {image} ...", end=" ", flush=True)

        result = call_llm(prompt, api_url, model)
        if result and len(result.split()) >= 100:
            out_file.write(json.dumps({"image": image, "sdxl_prompt": result}, ensure_ascii=False) + "\n")
            out_file.flush()
            print(f"OK ({len(result.split())} words)")
            success += 1
        else:
            print("FAILED" + (f" ({len(result.split())} words — too short)" if result else ""))
            failed += 1

        time.sleep(delay)

    out_file.close()
    print(f"\nDone — {success} converted, {failed} failed → {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert extracted descriptions to SDXL prompts")
    parser.add_argument("--input", required=True, help="Path to training_data_source.jsonl")
    parser.add_argument("--output", default="converted_prompts.jsonl", help="Output path")
    parser.add_argument("--api_url", default="http://localhost:8000/v1/chat/completions")
    parser.add_argument("--model", default="QuantTrio/Qwen3-VL-32B-Instruct-AWQ")
    parser.add_argument("--delay", type=float, default=0.5)
    args = parser.parse_args()
    convert(args.input, args.output, args.api_url, args.model, args.delay)
