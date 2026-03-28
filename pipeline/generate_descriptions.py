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
    --model your-model-name \
    --workers 8
"""

import json
import time
import argparse
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

import requests


# ---------------------------------------------------------------------------
# Prompt
# ---------------------------------------------------------------------------

INPUT_GEN_PROMPT = """
You will be given metadata extracted from a vintage poster. Your task is to generate 3 variations of user input as if different people were briefing a poster generator tool.

Each variation has two fields:
- user_subject: what the poster is about — the subject, purpose, product, or event. 1-2 sentences. Vary specificity across the 3 variations (one vague, one moderate, one detailed). Never mention specific venue names, addresses, or proper nouns unless they are style-defining.
- design_brief: the desired visual style, mood, and era. 1-2 sentences. Should sound like a real person describing a feeling or aesthetic, not a tag dump. Vary how style is referenced — sometimes by era, sometimes by mood/feeling, sometimes by explicit movement name.

Examples of the tone to aim for:
- user_subject: "A poster advertising a cabaret show"
  design_brief: "Dark and atmospheric, feels like 1920s Paris, Art Deco with a hint of mystery"
- user_subject: "Theatre advertisement for a dramatic play starring a famous actress"
  design_brief: "Elegant and ornate, flowing Art Nouveau lines, warm earthy tones, belle époque feeling"
- user_subject: "An ad for a high-end department store's annual art exhibition"
  design_brief: "Sophisticated and modern, geometric and bold, early 20th century European style"

Return JSON in this exact structure:
{{
  "inputs": [
    {{"user_subject": "...", "design_brief": "..."}},
    {{"user_subject": "...", "design_brief": "..."}},
    {{"user_subject": "...", "design_brief": "..."}}
  ]
}}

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
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": "You are a creative assistant. Output only valid JSON."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.9,
        "top_p": 0.8,
        "max_tokens": 800,
        "presence_penalty": 1.5,
        "top_k": 20,
        "chat_template_kwargs": {"enable_thinking": False},
    }

    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(api_url, json=payload, timeout=60)
            response.raise_for_status()
            content = response.json()["choices"][0]["message"]["content"].strip()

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
    max_workers: int = 8,
):
    print("Loading extracted data...")
    records = load_jsonl(extracted_path)

    print(f"Checking for existing output at {out_path}...")
    already_done = load_existing(out_path)
    if already_done:
        print(f"  Resuming — {len(already_done)} already processed")

    # Filter to pending records
    pending = []
    for record in records:
        image = record.get("image", "")
        if image in already_done:
            continue
        try:
            content = parse_content(record.get("content", {}))
        except (json.JSONDecodeError, TypeError):
            continue
        poster_style = content.get("poster_style", {})
        subject = poster_style.get("subject", "")
        tags = poster_style.get("tags", [])
        if not subject and not tags:
            continue
        pending.append((image, subject, tags))

    print(f"  {len(pending)} records to process with {max_workers} workers")

    write_lock = threading.Lock()
    out_file = open(out_path, "a", encoding="utf-8")
    success, failed = 0, 0
    total = len(pending)

    def process(item):
        image, subject, tags = item
        prompt = INPUT_GEN_PROMPT.format(subject=subject, tags=", ".join(tags))
        result = call_llm(prompt, api_url, model)
        return image, result

    pending_iter = iter(pending)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {}
        for _ in range(max_workers):
            try:
                item = next(pending_iter)
                futures[executor.submit(process, item)] = item
            except StopIteration:
                break

        completed = 0
        while futures:
            done, _ = wait(futures.keys(), timeout=120, return_when=FIRST_COMPLETED)

            if not done:
                print("\n⚠️  Worker stall detected")
                break

            for future in done:
                item = futures.pop(future)
                image = item[0]
                completed += 1

                try:
                    _, result = future.result()
                    if result and "inputs" in result and len(result["inputs"]) >= 1:
                        out_record = {"image": image, "inputs": result["inputs"]}
                        with write_lock:
                            out_file.write(json.dumps(out_record, ensure_ascii=False) + "\n")
                            out_file.flush()
                        print(f"  [{completed}/{total}] OK {image} ({len(result['inputs'])} descriptions)")
                        success += 1
                    else:
                        print(f"  [{completed}/{total}] FAILED {image}")
                        failed += 1
                except Exception as e:
                    print(f"  [{completed}/{total}] ERROR {image}: {e}")
                    failed += 1

                # Refill slot
                try:
                    new_item = next(pending_iter)
                    futures[executor.submit(process, new_item)] = new_item
                except StopIteration:
                    pass

    out_file.close()
    print(f"\nDone — {success} succeeded, {failed} failed → {out_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate synthetic input descriptions for LoRA training"
    )
    parser.add_argument("--extracted", default="../data/training_data_source.jsonl", help="Path to training_data_source.jsonl")
    parser.add_argument("--out", default="../data/descriptions.jsonl", help="Output path")
    parser.add_argument("--api_url", default="http://127.0.0.1:8000/v1/chat/completions")
    parser.add_argument("--model", required=True, help="Model name")
    parser.add_argument("--workers", type=int, default=8, help="Parallel workers")
    args = parser.parse_args()

    generate(
        extracted_path=args.extracted,
        out_path=args.out,
        api_url=args.api_url,
        model=args.model,
        max_workers=args.workers,
    )
