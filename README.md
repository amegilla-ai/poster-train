# Poster Training Data Pipeline

> ⚠️ **DO NOT use the Streamlit app's Save button while the extraction notebook is running.** The app overwrites the entire JSONL on Save and will erase any records appended by the notebook since it started. Close the app or simply don't save until the notebook has finished.

A pipeline for extracting structured training data from historical poster images, then assembling it into LoRA fine-tuning datasets for the [poster-gen](../poster-gen-qwen-main) app.

## Overview

The pipeline has two phases:

1. **Extraction** — A VLM analyses poster images and extracts structured JSON (typography, style, bounding boxes, image descriptions). A Streamlit app lets you review and curate the results.
2. **Assembly** — The curated data is enriched (Flux Klein prompt conversion, palette extraction, input description generation) and assembled into training pairs that exactly match the JSON structures the poster-gen pipeline sends to and receives from each LoRA at inference time.

---

## Components

### Extraction & Review

| File | Purpose |
|------|---------|
| `PosterAnalysisOptimised.ipynb` | Main VLM extraction notebook |
| `review_json_bbox.py` | Streamlit review and editing app |
| `utilities.py` | JSONL maintenance utilities (dedupe, clean, migrate, etc.) |
| `training_data_source.jsonl` | Raw extraction output |
| `redo_queue.txt` | Images flagged for reprocessing |
| `removed_records.jsonl` | Records removed from the dataset |
| `failures.jsonl` | Records that failed to parse |

### Assembly

| File | Purpose |
|------|---------|
| `generate_descriptions.py` | Generates 3 synthetic user descriptions per poster via LLM (subject + style brief per variation) |
| `convert_image_prompts.py` | Converts extracted descriptions into Flux Klein-optimised prompts via LLM |
| `extract_palettes.py` | Extracts color palettes from poster images via k-means (no LLM) |
| `assemble_training_data.py` | Combines all sources into final LoRA training JSONL files |

---

## Requirements

- Python 3.10+
- CUDA GPU (tested on unified memory setup)
- vLLM serving Qwen3-VL-32B-Instruct-AWQ locally on port 8000
- Python packages: `streamlit`, `pillow`, `torch`, `openai`, `numpy`

---

## Phase 1: Extraction

### 1. Start the vision model

For **Qwen3-VL-32B** (high quality, slower):
```bash
~/vllm/spark-vllm-docker/launch-cluster.sh --solo exec vllm serve QuantTrio/Qwen3-VL-32B-Instruct-AWQ \
  --quantization awq_marlin \
  --gpu-memory-utilization 0.7 \
  --max-model-len 16000 \
  --max-num-seqs 40 \
  --max-num-batched-tokens 8096 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --trust-remote-code \
  --dtype bfloat16 \
  --attention-backend flashinfer \
  --uvicorn-log-level info
```

For **Qwen3.5-4B** (faster, lighter):
```bash
~/vllm/spark-vllm-docker/launch-cluster.sh --solo exec vllm serve QuantTrio/Qwen3.5-4B-AWQ \
  --quantization awq_marlin \
  --gpu-memory-utilization 0.5 \
  --max-model-len 16000 \
  --max-num-seqs 40 \
  --max-num-batched-tokens 8096 \
  --enable-prefix-caching \
  --enable-chunked-prefill \
  --trust-remote-code \
  --dtype bfloat16 \
  --attention-backend flashinfer \
  --enforce-eager
```

### 2. Configure the notebook

In cell 5, set:

```python
MAX_PARALLEL_REQUESTS = 40
OUTPUT_FILE = "training_data_source.jsonl"
MODEL_ID = "QuantTrio/Qwen3-VL-32B-Instruct-AWQ"
```

Set the image source — either a redo queue file or a folder:

```python
redo_queue = Path("redo_queue.txt")
image_files = []
if redo_queue.exists():
    with open(redo_queue, 'r') as f:
        image_files = [Path(line.strip()) for line in f if line.strip() and Path(line.strip()).exists()]
else:
    folder = Path("/path/to/your/images")
    image_files = list(folder.glob("*.jpg")) + list(folder.glob("*.png")) + list(folder.glob("*.webp"))
```

### 3. Run the notebook

Run all cells. Progress is printed as each image completes:

```
✅ poster.png: processed in 42.3s
💾 1/66 (42.3 s/img) | RAM Cleaned
```

Failed records are written to `failures.jsonl` for inspection.

### 4. Review and curate

```bash
streamlit run review_json_bbox.py
```

Features: bounding box overlay, element editing, record removal, redo queue. See [Streamlit Review App](#streamlit-review-app) below.

---

## Phase 2: Assembly (run from project root, not inside container)

Once extraction is complete and reviewed, run these steps to produce final training data. All scripts are resumable — they skip already-processed records.

### 1. Extract palettes (no LLM needed)

```bash
cd pipeline && python extract_palettes.py
```

Runs k-means clustering on each poster image to extract `primary`, `secondary`, `accent` colors, `background_tone`, `font_on_light`, and `font_on_dark`. Fast — a few seconds per image.

### 2. Generate input descriptions (needs LLM)

```bash
cd pipeline && python generate_descriptions.py --api_url http://localhost:8000/v1/chat/completions --model QuantTrio/Qwen3.5-9B-AWQ --workers 20
```

Generates 3 synthetic user input variations per poster. Each variation has two fields matching the inference UI:
- `user_subject` — what the poster is about (vague/moderate/detailed across variations)
- `design_brief` — the desired style, mood, and era in natural language

### 3. Convert image prompts to Flux Klein format (needs LLM)

```bash
cd pipeline && python convert_image_prompts.py --api_url http://localhost:8000/v1/chat/completions --model QuantTrio/Qwen3.5-9B-AWQ --workers 40
```

The VLM extraction produces poster *descriptions* ("a young girl seated in a chair..."). This script rewrites them into Flux Klein generation prompts (80–150 words, style anchor first, ends with "No text. No lettering. No typography.").

### 4. Assemble training data

```bash
cd pipeline && python assemble_training_data.py
```

`--prompts` and `--palettes` are optional. Without them, the assembler uses raw extracted image prompts and omits palette from the output.

Produces:
- `training/lora1_design_training.jsonl`
- `training/lora2_layout_training.jsonl`

---

## How Training Data Maps to Inference

The poster-gen app uses two LoRA adapters on a single vLLM instance. The training data exactly mirrors what each LoRA sees at inference.

### LoRA 1 — Design (`image-prompt` adapter)

At inference, the user provides a description, style, and text elements. The pipeline builds a sanitised input and the LoRA generates the visual design direction.

**Training input** (matches `Pipeline._build_sanitized_design_input()`):
```json
{
  "canvas_width": 1028,
  "canvas_height": 1387,
  "orientation": "portrait",
  "user_subject": "A dark moody Art Nouveau poster for a French dairy",
  "design_brief": "Elegant and ornate, flowing organic lines, warm earthy tones, belle époque feeling",
  "typography_requirements": "Layout contains: dominant display text (headline): 4 words, 2 line(s), ~30 chars; ..."
}
```

**Training output** (matches `1_design_prompt.txt` output format):
```json
{
  "final_image_prompt": "Art Nouveau lithograph poster, flowing organic linework...",
  "style_tags": ["art_nouveau", "early_20th_century", "lithograph", "elegant", "ornate"],
  "font_style_tags": "Elegant high-contrast script typeface with flowing curves and decorative swashes; Classic serif with moderate contrast and clean legible strokes",
  "palette": {
    "primary": [0.76, 0.65, 0.42, 1.0],
    "secondary": [0.29, 0.36, 0.14, 1.0],
    "accent": [0.72, 0.22, 0.15, 1.0],
    "background_tone": "warm",
    "font_on_light": [0.1, 0.1, 0.1, 1.0],
    "font_on_dark": [0.95, 0.92, 0.85, 1.0]
  }
}
```

### LoRA 2 — Layout (`layout` adapter)

Takes the LoRA 1 output plus text elements and generates bounding boxes, colors, and layout properties.

**Training input** (matches `LayoutPredictor.predict_layout()` call):
```json
{
  "canvas": {"width": 1028, "height": 1387},
  "design": { "...LoRA 1 output..." },
  "elements": [
    {"order": 0, "text": "WALES", "role": "headline", "word_count": 1, "chars_count": 5, "lines": 1}
  ]
}
```

**Training output** (matches `2_layout_prompt.txt` output format):
```json
{
  "elements": [
    {
      "order": 0, "text": "WALES", "role": "headline",
      "word_count": 1, "chars_count": 5, "lines": 1,
      "bbox": [310, 830, 680, 950],
      "layout": "straight", "rotation": 0, "alignment": "center",
      "font_size_ratio": 0.72,
      "color": [0.2, 0.1, 0.1, 1.0]
    }
  ]
}
```

### Data flow at inference

```
User input → LoRA 1 (design) → LoRA 2 (layout) → Image gen (Flux Klein)
                                                  → Font selection (base model)
                                                  → VLM analysis (base model + image)
                                                  → Cairo/Pango rendering
                                                  → Post-render refinement loop
```

The palette flows into image generation (appended to the Flux Klein prompt) and VLM analysis (used for font color decisions). `font_style_tags` flows into the font selection stage.

---

## Data Sources

Every field in the training output comes from real data:

| Training field | Source |
|---------------|--------|
| `final_image_prompt` | LLM conversion of VLM-extracted descriptions, or raw extracted |
| `style_tags` | VLM-extracted tags |
| `font_style_tags` | VLM-extracted `font_description` fields (headline + subheading) |
| `palette` | k-means pixel clustering on poster images |
| `bbox`, `rotation`, `layout`, `alignment`, `color`, `curve_strength` | VLM-extracted |
| `font_size_ratio` | Calculated from extracted bbox + word count + line count |
| `user_subject` (input) | LLM-generated natural language brief from extracted subject + tags |
| `design_brief` (input) | LLM-generated natural language style description from extracted subject + tags |
| `typography_requirements` (input) | Derived from extracted element text/role/counts |

---

## Streamlit Review App

Launch with:

```bash
streamlit run review_json_bbox.py
```

- **Three-column layout** — Elements (left), Image (centre, sticky), Style (right)
- **Bounding box overlay** — labelled E1, E2 etc. on the image
- **Line number navigation** — jump to any record by number or image name
- **Element editing** — text, role, alignment, layout, rotation, curve strength, font description, colour, bbox coordinates
- **Flag for deletion** — mark elements with 🗑️, they are removed on Save
- **Remove Record** — moves the entire record to `removed_records.jsonl`
- **Redo Queue** — 🔄 button writes the image's full path to `redo_queue.txt` for reprocessing

Do **not** hit Save while the extraction notebook is actively writing to the JSONL.

---

## Phase 3: Training

### 1. Start the Unsloth container

From the project root:

```bash
docker run -it \
    --gpus=all \
    --net=host \
    --ipc=host \
    --ulimit memlock=-1 \
    --ulimit stack=67108864 \
    -v $(pwd):$(pwd) \
    -v $HOME/.cache/huggingface:/root/.cache/huggingface \
    -w $(pwd) \
    unsloth-dgx-spark
```

### 2. Train the LoRA adapters

Inside the container, from the project root:

```bash
# Train LoRA 1 — design (image prompt + palette + style tags)
python pipeline/train_lora.py --lora design

# Train LoRA 2 — layout (bounding boxes, colors, font sizes)
python pipeline/train_lora.py --lora layout
```

Adapters are saved to `lora_adapters/design/final/` and `lora_adapters/layout/final/`.

**If you hit OOM**, reduce batch size and sequence length:
```bash
python pipeline/train_lora.py --lora design --batch_size 2 --grad_accum 8 --max_seq_length 2048
```

**All training arguments:**

| Argument | Default | Description |
|----------|---------|-------------|
| `--lora` | required | `design` or `layout` |
| `--epochs` | 4 | Training epochs |
| `--batch_size` | 4 | Per-device batch size |
| `--grad_accum` | 4 | Gradient accumulation steps (effective batch = batch_size × grad_accum) |
| `--lr` | 2e-4 | Learning rate |
| `--max_seq_length` | 4096 | Max token sequence length |

### 3. Serving with vLLM

Both adapters can be served from a single vLLM instance using dynamic LoRA loading:

```bash
vllm serve Qwen/Qwen3.5-27B \
  --enable-lora \
  --max-loras 2 \
  --lora-modules design=lora_adapters/design/final layout=lora_adapters/layout/final
```

---

## Utilities

```bash
python tools/utilities.py migrate          # Add missing alignment fields
python tools/utilities.py clean            # Fix double-serialised JSON
python tools/utilities.py dedupe           # Remove duplicates (keeps last)
python tools/utilities.py dedupe --keep first
python tools/utilities.py check --folder /path/to/images   # Find unprocessed images
python tools/utilities.py combine          # Merge multiple JSONL files
python tools/utilities.py add_meta --word Oz               # Tag records by path keyword
python tools/utilities.py change_paths --old /old/ --new /new/  # Bulk path replace
```

All modifying commands create a timestamped `.bak` backup first.

---

## Extracted Record Format

Each line in `training_data_source.jsonl`:

```json
{
  "image": "poster.png",
  "size": [1028, 1451],
  "image_path": "/full/path/to/poster.png",
  "content": {
    "poster_style": {
      "subject": "travel advertisement for Wales",
      "typographic_strategy": "...",
      "tags": ["1930s", "art_deco", "travel"]
    },
    "image_prompt": "A vibrant landscape illustration...",
    "elements": [
      {
        "text": "WALES",
        "role": "headline",
        "reading_order": 1,
        "font_description": "Heavy bold condensed sans-serif...",
        "color": [0.2, 0.1, 0.1, 1.0],
        "bbox": [310, 830, 680, 950],
        "rotation": 0,
        "layout": "straight",
        "alignment": "center",
        "curve_strength": ""
      }
    ]
  },
  "total_time": 42.3
}
```

Bounding boxes are normalised to 0–1000 space. Color is RGBA 0.0–1.0.

---

## Notes

- Images smaller than 512×32 pixels are upscaled before inference — `size` stores original dimensions
- Extraction runs with `temperature=0.7` and `presence_penalty=1.5`
- `MAX_PARALLEL_REQUESTS=40` works well for the 32B model; reduce if you see timeouts
- Failed records go to `failures.jsonl` with raw response for inspection
- All assembly scripts are resumable — they check what's already processed
