"""
Convert lora1 and lora2 training JSONL files to Unsloth-compatible format.
Output uses the instruction format:
  {"instruction": "<json string of input>", "input": "", "output": "<json string of output>"}
"""

import json
from pathlib import Path

FILES = [
    ("training/lora1_design_training.jsonl", "training/lora1_design_unsloth.jsonl"),
    ("training/lora2_layout_training.jsonl", "training/lora2_layout_unsloth.jsonl"),
]

for src_path, dst_path in FILES:
    src = Path(src_path)
    dst = Path(dst_path)
    count = 0
    with src.open() as f_in, dst.open("w") as f_out:
        for line in f_in:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)
            out = {
                "instruction": json.dumps(record["input"], ensure_ascii=False),
                "input": "",
                "output": json.dumps(record["output"], ensure_ascii=False),
            }
            f_out.write(json.dumps(out, ensure_ascii=False) + "\n")
            count += 1
    print(f"{src_path} -> {dst_path} ({count} records)")
