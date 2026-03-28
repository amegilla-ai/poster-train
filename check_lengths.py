import json
from transformers import AutoTokenizer

tokenizer = AutoTokenizer.from_pretrained("Qwen/Qwen2.5-7B-Instruct")

for path in ["training/lora1_design_training.jsonl", "training/lora2_layout_training.jsonl"]:
    lengths = []
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            text = json.dumps(r["input"]) + json.dumps(r["output"])
            lengths.append(len(tokenizer.encode(text)))
    lengths.sort()
    print(f"{path}: min={lengths[0]} max={lengths[-1]} median={lengths[len(lengths)//2]} p95={lengths[int(len(lengths)*0.95)]}")
