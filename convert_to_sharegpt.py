#!/usr/bin/env python3
"""Convert Alpaca-format JSONL to ShareGPT format for Qwen3.5 Docker training."""

import json
import sys
from pathlib import Path


def convert(input_path: Path, output_path: Path, system_prompt: str = ""):
    records = []
    with open(input_path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            conversations = []
            if system_prompt:
                conversations.append({"role": "system", "content": system_prompt})
            user_content = row["instruction"]
            if row.get("input"):
                user_content += "\n" + row["input"]
            conversations.append({"role": "user", "content": user_content})
            conversations.append({"role": "assistant", "content": row["output"]})
            records.append({"conversations": conversations})

    with open(output_path, "w") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")

    print(f"{input_path.name} -> {output_path.name}: {len(records)} records")


if __name__ == "__main__":
    base = Path("/home/haidij/Projects/poster-train/training")
    out = Path("/home/haidij/qwen-train/data")
    out.mkdir(parents=True, exist_ok=True)

    convert(
        base / "lora1_design_unsloth.jsonl",
        out / "lora1_design_sharegpt.jsonl",
        system_prompt="You are a poster design expert. Given a design brief and canvas specifications, output a JSON object with the image prompt, style tags, font style tags, and color palette.",
    )

    convert(
        base / "lora2_layout_unsloth.jsonl",
        out / "lora2_layout_sharegpt.jsonl",
        system_prompt="You are a poster layout expert. Given canvas dimensions, design style, and text element specifications, output a JSON object with bounding boxes, layout, rotation, and alignment for each text element.",
    )
