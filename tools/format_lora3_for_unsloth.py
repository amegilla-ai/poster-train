"""
Format lora3_vlm_training.jsonl into a HuggingFace dataset with PIL images
for Unsloth Studio vision fine-tuning.

Output: training/lora3_vlm_unsloth/ (HuggingFace dataset directory)

Usage:
  cd /home/haidij/Projects/poster-train
  python tools/format_lora3_for_unsloth.py
"""

import json
from pathlib import Path
from PIL import Image
from datasets import Dataset, Features, Value, Image as HFImage


SYSTEM_PROMPT = (
    "You are a poster art director. Given a poster background image and a layout "
    "with text element positions, analyse the image and return optimal bbox and color "
    "for each element to maximise legibility and visual coherence."
)

SRC = Path("training/lora3_vlm_training.jsonl")
OUT = Path("training/lora3_vlm_unsloth")


def build_user_text(record: dict) -> str:
    inp = record["input"]
    return (
        "Analyse this poster background image.\n\n"
        "Layout:\n" + json.dumps(inp, ensure_ascii=False, indent=2)
    )


def main():
    print(f"Loading {SRC}...")
    rows = []
    skipped = 0

    with SRC.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            img_path = Path(record["image_path"])
            if not img_path.exists():
                skipped += 1
                continue

            try:
                img = Image.open(img_path).convert("RGB")
            except Exception as e:
                print(f"  SKIP {img_path.name}: {e}")
                skipped += 1
                continue

            user_text = build_user_text(record)
            assistant_text = json.dumps(record["output"], ensure_ascii=False)

            rows.append({
                "image": img,
                "user_text": user_text,
                "assistant_text": assistant_text,
            })

    print(f"  {len(rows)} records loaded, {skipped} skipped")

    def to_conversation(row):
        return {
            "messages": [
                {
                    "role": "system",
                    "content": [{"type": "text", "text": SYSTEM_PROMPT}],
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": row["user_text"]},
                        {"type": "image", "image": row["image"]},
                    ],
                },
                {
                    "role": "assistant",
                    "content": [{"type": "text", "text": row["assistant_text"]}],
                },
            ]
        }

    print("Building dataset...")
    dataset = Dataset.from_list(rows)
    dataset = dataset.cast_column("image", HFImage())
    dataset = dataset.map(to_conversation, remove_columns=["image", "user_text", "assistant_text"])

    print(f"Saving to {OUT}...")
    OUT.mkdir(parents=True, exist_ok=True)
    dataset.save_to_disk(str(OUT))
    print(f"Done — {len(dataset)} examples saved to {OUT}")
    print("\nLoad in Unsloth Studio by pointing it at:")
    print(f"  {OUT.absolute()}")


if __name__ == "__main__":
    main()
