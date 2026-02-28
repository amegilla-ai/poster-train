"""
generate_descriptions.py

Generates 3 synthetic natural language input descriptions per poster
by calling a local LLM with the INPUT_GEN_PROMPT.

Reads:  extracted_data.jsonl
Writes: descriptions.jsonl

Usage:
  python generate_descriptions.py \
    --extracted extracted_data.jsonl \
    --out descriptions.jsonl \
    --api_url http://127.0.0.1:8000/v1/chat/completions \
    --model your-model-name
"""

import json
import time
import argparse
from pathlib import Path

import requests


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

INPUT_GEN_PROMPT = """
You will be given metadata extracted from a vintage poster. Your task is to generate 3 natural language descriptions of this poster as if different people were describing their idea for it in a creative tool UI.

Each description should:
- Sound like a real person's casual creative brief, not a metadata dump
- Vary in specificity — one vague, one moderate, one detailed
- Capture the mood, style, subject and era naturally from the tags
- Vary in how they reference the style — sometimes by era, sometimes by feeling, sometimes by explicit style name
- Never mention specific venue names, addresses, or proper nouns from the subject unless they are style-defining
- Be 1-3 sentences maximum

Examples of the tone and variety you should aim for:
- "A dark, moody 1920s theatre poster with geometric Art Deco styling"
- "I want something sophisticated and mysterious, like an old play advertisement, very geometric and modern feeling"
- "Art Deco poster for a murder mystery play, elegant and a bit sinister, 1920s style with bold geometric typography"

Return JSON in this exact structure:
{
  "inputs": [
    "first variation",
    "second variation",
    "third variation"
  ]
}

Poster metadata:
Subject: {subject}
Tags: {tags}

Output only valid JSON.
"""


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


def load_existing(path: str) -> set[str]:
    """Load already-processed image names to allow resuming."""
    done = set()
    p = Path(path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    rec = json.loads(line)
                    if "image" in rec:
                        done.add(rec["image"])
                except json.JSONDecodeError:
                    pass
    return done


def parse_content(raw) -> dict:
    if isinstance(raw, dict):
        return raw
    return json.loads(raw)


def call_llm(
    prompt: str,
    api_url: str,
    model: str,
    max_retries: int = 3,
    retry_delay: float = 5.0,
) -> dict | None:
    """Call local LLM API and return parsed JSON output."""
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": "You are a creative assistant. Output only valid JSON.",
            },
            {
                "role": "user",
                "content": prompt,
            },
        ],
        "temperature": 0.9,
        "max_tokens": 512,
    }

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(api_url, json=payload, timeout=60)
            response.raise_for_status()
            data = response.json()
            content = data["choices"][0]["message"]["content"].strip()

            # Strip markdown fences if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            content = content.strip()

            return json.loads(content)

        except (requests.RequestException, KeyError, json.JSONDecodeError) as e:
            print(f"    Attempt {attempt}/{max_retries} failed: {e}")
            if attempt < max_retries:
                time.sleep(retry_delay)

    return None


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def generate(
    extracted_path: str,
    out_path: str,
    api_url: str,
    model: str,
    delay: float = 0.5,
):
    print("Loading extracted data...")
    records = load_jsonl(extracted_path)

    print(f"Checking for existing output at {out_path}...")
    already_done = load_existing(out_path)
    if already_done:
        print(f"  Resuming — {len(already_done)} already processed")

    out_file = open(out_path, "a", encoding="utf-8")
    success = 0
    failed = 0

    for i, record in enumerate(records, 1):
        image = record.get("image", f"unknown_{i}")

        if image in already_done:
            print(f"  [{i}/{len(records)}] SKIP {image} — already done")
            continue

        # Parse content
        try:
            content = parse_content(record.get("content", {}))
        except (json.JSONDecodeError, TypeError) as e:
            print(f"  [{i}/{len(records)}] SKIP {image} — parse error: {e}")
            failed += 1
            continue

        poster_style = content.get("poster_style", {})
        subject = poster_style.get("subject", "")
        tags = poster_style.get("tags", [])

        if not subject and not tags:
            print(f"  [{i}/{len(records)}] SKIP {image} — no subject or tags")
            failed += 1
            continue

        # Build prompt
        prompt = INPUT_GEN_PROMPT.format(
            subject=subject,
            tags=", ".join(tags),
        )

        print(f"  [{i}/{len(records)}] {image} ...", end=" ", flush=True)
        result = call_llm(prompt, api_url, model)

        if result and "inputs" in result and len(result["inputs"]) >= 1:
            out_record = {
                "image": image,
                "inputs": result["inputs"],
            }
            out_file.write(json.dumps(out_record, ensure_ascii=False) + "\n")
            out_file.flush()
            print(f"OK ({len(result['inputs'])} descriptions)")
            success += 1
        else:
            print("FAILED")
            failed += 1

        time.sleep(delay)

    out_file.close()

    print(f"\nDone — {success} succeeded, {failed} failed")
    print(f"Output written to {out_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic input descriptions for LoRA training"
    )
    parser.add_argument("--extracted", required=True, help="Path to extracted_data.jsonl")
    parser.add_argument("--out", default="descriptions.jsonl", help="Output path")
    parser.add_argument("--api_url", default="http://127.0.0.1:8000/v1/chat/completions", help="LLM API endpoint")
    parser.add_argument("--model", required=True, help="Model name")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay between requests in seconds")
    args = parser.parse_args()

    generate(
        extracted_path=args.extracted,
        out_path=args.out,
        api_url=args.api_url,
        model=args.model,
        delay=args.delay,
    )
