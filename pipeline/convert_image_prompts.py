"""
convert_image_prompts.py

Converts extracted poster descriptions (image_prompt) into Flux Klein-optimised
generation prompts.

Reads training_data_source.jsonl, calls a local LLM to rewrite each
image_prompt, and writes the results to converted_prompts.jsonl.

The assembler can then use the converted prompts instead of the raw
extracted descriptions.

Usage:
  python convert_image_prompts.py \\
    --input training_data_source.jsonl \\
    --output converted_prompts.jsonl \\
    --api_url http://localhost:8000/v1/chat/completions \\
    --model QuantTrio/Qwen3-VL-32B-Instruct-AWQ \\
    --workers 8
"""

import json
import time
import argparse
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED

import requests


CONVERT_PROMPT = """You are rewriting a poster description into a Flux Klein image generation prompt.

ORIGINAL DESCRIPTION:
{description}

POSTER TAGS: {tags}

Rewrite this into a single flowing paragraph optimised for FLUX.2 Klein (a guidance-distilled text-to-image model). Follow this internal order exactly:

[1] STYLE ANCHOR (first 3–5 tokens): Name the exact art movement, print process, and era. e.g. "Art Nouveau lithograph poster illustration," or "1960s screen-print travel poster,"

[2] SUBJECT + COMPOSITION: Describe figures, objects, and scene elements with exact spatial relationships — position, orientation, direction faced. Never list elements; always describe how they relate to each other. Use precise directional language.

[3] COLOUR & SURFACE: Specific colours, tones, gradients. Era-authentic surface textures, print quality, paper feel, ink coverage.

[4] ATMOSPHERE: Lighting quality and mood in one or two sentences.

TARGET LENGTH: 80–150 words. Flux Klein is prompt-efficient — concise and precise beats long and elaborate. Use more words only when spatial complexity genuinely requires it.

HARD RULES:
- MUST NOT reference text, words, typography, fonts, signs, labels, lettering, titles, or any written language
- MUST NOT name brands, titles, or proper nouns from the description
- MUST NOT use: "dynamic composition", "vibrant colors", "stunning", "beautiful", "eye-catching"
- MUST begin with style/medium/era descriptors
- MUST end with: "No text. No lettering. No typography."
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
        "top_p": 0.8,
        "max_tokens": 600,
        "presence_penalty": 1.5,
        "top_k": 20,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.post(api_url, json=payload, timeout=120)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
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


def convert(input_path: str, output_path: str, api_url: str, model: str, max_workers: int = 8):
    records = load_jsonl(input_path)
    already_done = load_existing(output_path)
    if already_done:
        print(f"Resuming — {len(already_done)} already done")

    # Build pending list
    pending = []
    for record in records:
        image = record.get("image", "")
        if image in already_done:
            continue
        try:
            content = parse_content(record.get("content", {}))
        except (json.JSONDecodeError, TypeError):
            continue
        description = content.get("image_prompt", "")
        tags = content.get("poster_style", {}).get("tags", [])
        if not description:
            continue
        pending.append((image, description, tags))

    total = len(pending)
    print(f"  {total} records to process with {max_workers} workers")

    write_lock = threading.Lock()
    out_file = open(output_path, "a", encoding="utf-8")
    success, failed = 0, 0

    def process(item):
        image, description, tags = item
        prompt = CONVERT_PROMPT.format(description=description, tags=", ".join(tags))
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
                    if result and len(result.split()) >= 60:
                        with write_lock:
                            out_file.write(json.dumps({"image": image, "flux_prompt": result}, ensure_ascii=False) + "\n")
                            out_file.flush()
                        print(f"  [{completed}/{total}] OK {image} ({len(result.split())} words)")
                        success += 1
                    else:
                        print(f"  [{completed}/{total}] FAILED {image}" + (f" ({len(result.split())} words)" if result else ""))
                        failed += 1
                except Exception as e:
                    print(f"  [{completed}/{total}] ERROR {image}: {e}")
                    failed += 1

                try:
                    new_item = next(pending_iter)
                    futures[executor.submit(process, new_item)] = new_item
                except StopIteration:
                    pass

    out_file.close()
    print(f"\nDone — {success} converted, {failed} failed → {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert extracted descriptions to Flux Klein prompts")
    parser.add_argument("--input", default="../data/training_data_source.jsonl", help="Path to training_data_source.jsonl")
    parser.add_argument("--output", default="../data/converted_prompts.jsonl", help="Output path")
    parser.add_argument("--api_url", default="http://localhost:8000/v1/chat/completions")
    parser.add_argument("--model", default="QuantTrio/Qwen3-VL-32B-Instruct-AWQ")
    parser.add_argument("--workers", type=int, default=8, help="Parallel workers")
    args = parser.parse_args()
    convert(args.input, args.output, args.api_url, args.model, args.workers)
