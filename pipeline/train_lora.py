"""
train_lora.py

Fine-tunes Qwen3.5 with LoRA on poster design/layout training data.
Run inside the Unsloth DGX Spark container from the project root.

Usage:
  # Train LoRA 1 (design) with 27B
  python pipeline/train_lora.py --lora design --model 27b

  # Train LoRA 2 (layout) with 9B
  python pipeline/train_lora.py --lora layout --model 9b

Outputs saved to:
  lora_adapters/27b/design/
  lora_adapters/27b/layout/
  lora_adapters/9b/design/
  lora_adapters/9b/layout/
"""

import os
import json
import argparse
from pathlib import Path

import torch

# Prevent Triton autotuning infinite loops / training stalls on DGX Spark
# torch._dynamo.config.disable = True
# os.environ['TORCH_COMPILE'] = '0'
# os.environ['TORCHINDUCTOR_DISABLE'] = '1'
# os.environ['DISABLE_AUTOTUNE'] = '1'
os.environ['TRITON_CACHE_DIR'] = '/tmp/triton_cache'
# os.environ['TRITON_CACHE_AUTOTUNING'] = '1'
# os.environ['TRITON_PRINT_AUTOTUNING'] = '0'
# torch.backends.cudnn.benchmark = False
# torch.backends.cudnn.deterministic = True

from datasets import Dataset
from unsloth import FastLanguageModel
from trl import SFTTrainer, SFTConfig


# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

MODELS = {
    "27b": "Qwen/Qwen3.5-27B",
    "9b":  "Qwen/Qwen3.5-9B",
}

LORA_RANK = 16
LORA_ALPHA = 16
TARGET_MODULES = ["q_proj", "k_proj", "v_proj", "o_proj",
                  "gate_proj", "up_proj", "down_proj"]

SYSTEM_PROMPTS = {
    "design": (
        "You are a poster design AI. Given a canvas size, subject description, style brief, "
        "and typography requirements, output a JSON object with: final_image_prompt, "
        "style_tags, font_style_tags, and palette."
    ),
    "layout": (
        "You are a poster layout AI. Given a canvas, design context, and list of text elements, "
        "output a JSON object with element bounding boxes, colors, font sizes, alignment, "
        "rotation, and layout properties."
    ),
}

DATA_PATHS = {
    "design": "training/lora1_design_training.jsonl",
    "layout": "training/lora2_layout_training.jsonl",
}


# ---------------------------------------------------------------------------
# Data formatting
# ---------------------------------------------------------------------------

def load_jsonl(path: str) -> list[dict]:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def format_record(record: dict, lora_type: str, tokenizer) -> dict:
    """Convert input/output pair to chat format."""
    input_str = json.dumps(record["input"], ensure_ascii=False)
    output_str = json.dumps(record["output"], ensure_ascii=False)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPTS[lora_type]},
        {"role": "user", "content": input_str},
        {"role": "assistant", "content": output_str},
    ]

    text = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=False,
    )
    return {"text": text}


def build_dataset(records: list[dict], lora_type: str, tokenizer) -> Dataset:
    formatted = [format_record(r, lora_type, tokenizer) for r in records]
    return Dataset.from_list(formatted)


# ---------------------------------------------------------------------------
# Training
# ---------------------------------------------------------------------------

def train(lora_type: str, model_size: str, epochs: int, batch_size: int, grad_accum: int, lr: float, max_seq_length: int = 4096):
    base_model = MODELS[model_size]
    output_dir = f"lora_adapters/{model_size}/{lora_type}"

    print(f"\n{'='*60}")
    print(f"Training LoRA: {lora_type}")
    print(f"Base model:    {base_model}")
    print(f"Rank:          {LORA_RANK}")
    print(f"Epochs:        {epochs}")
    print(f"{'='*60}\n")

    # Load model
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=base_model,
        max_seq_length=max_seq_length,
        dtype=None,  # auto — bfloat16 on Ampere+
        load_in_4bit=False,  # full precision LoRA — 128GB unified has headroom
    )

    # Unsloth may return a VL Processor instead of a plain tokenizer — unwrap it
    if hasattr(tokenizer, "tokenizer"):
        tokenizer = tokenizer.tokenizer

    model = FastLanguageModel.get_peft_model(
        model,
        r=LORA_RANK,
        lora_alpha=LORA_ALPHA,
        target_modules=TARGET_MODULES,
        lora_dropout=0.0,
        bias="none",
        use_gradient_checkpointing=False,
        random_state=42,
    )

    # Load and format data
    data_path = DATA_PATHS[lora_type]
    print(f"Loading data from {data_path}...")
    records = load_jsonl(data_path)
    print(f"  {len(records)} records")

    dataset = build_dataset(records, lora_type, tokenizer)
    print(f"  Dataset built: {len(dataset)} examples")

    # Check sequence lengths and auto-fit max_seq_length if not explicitly set
    lengths = [len(tokenizer.encode(ex["text"])) for ex in dataset]
    actual_max = max(lengths)
    print(f"  Sequence lengths — min: {min(lengths)}, max: {actual_max}, mean: {sum(lengths)//len(lengths)}")

    # Round up to next power of 2, cap at requested max_seq_length
    auto_seq_length = 1
    while auto_seq_length < actual_max:
        auto_seq_length *= 2
    if auto_seq_length < max_seq_length:
        print(f"  Auto-fitting max_seq_length: {max_seq_length} → {auto_seq_length} (based on data)")
        max_seq_length = auto_seq_length

    over = sum(1 for l in lengths if l > max_seq_length)
    if over:
        print(f"  ⚠️  {over} examples exceed {max_seq_length} tokens — will be truncated")

    # Train
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        args=SFTConfig(
            output_dir=output_dir,
            num_train_epochs=epochs,
            per_device_train_batch_size=batch_size,
            gradient_accumulation_steps=grad_accum,
            learning_rate=lr,
            lr_scheduler_type="cosine",
            warmup_ratio=0.05,
            bf16=True,
            logging_steps=10,
            save_strategy="steps",
            save_steps=50,
            dataset_text_field="text",
            max_seq_length=max_seq_length,
            optim="adamw_torch_fused",
            packing=True,  # pack short sequences for efficiency
            report_to="none",
        ),
    )

    print("\nStarting training...")
    trainer.train()

    # Save final adapter
    final_path = f"{output_dir}/final"
    model.save_pretrained(final_path)
    tokenizer.save_pretrained(final_path)
    print(f"\n✅ Adapter saved to {final_path}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train LoRA adapter for poster generation")
    parser.add_argument("--lora", required=True, choices=["design", "layout"], help="Which LoRA to train")
    parser.add_argument("--model", default="27b", choices=["27b", "9b"], help="Model size")
    parser.add_argument("--epochs", type=int, default=4)
    parser.add_argument("--batch_size", type=int, default=4)
    parser.add_argument("--grad_accum", type=int, default=4)
    parser.add_argument("--lr", type=float, default=2e-4)
    parser.add_argument("--max_seq_length", type=int, default=4096)
    args = parser.parse_args()

    train(
        lora_type=args.lora,
        model_size=args.model,
        epochs=args.epochs,
        batch_size=args.batch_size,
        grad_accum=args.grad_accum,
        lr=args.lr,
        max_seq_length=args.max_seq_length,
    )
