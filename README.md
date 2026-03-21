# Poster Training Data Pipeline

> ⚠️ **DO NOT use the Streamlit app's Save button while the extraction notebook is running.** The app overwrites the entire JSONL on Save and will erase any records appended by the notebook since it started. Close the app or simply don't save until the notebook has finished.

A pipeline for extracting structured training data from historical poster images using a local vision-language model, plus a Streamlit review and editing tool.

## Overview

The pipeline takes a folder of poster images and uses a locally hosted Qwen3-VL vision model to extract structured JSON describing each poster's typography, style metadata, image generation prompt, and text element bounding boxes. The output is a JSONL file used for LoRA fine-tuning.

A companion Streamlit app allows you to review, edit, and curate the extracted data — correcting bounding boxes, editing text fields, deleting bad elements, and flagging images for reprocessing.

---

## Components

| File | Purpose |
|------|---------|
| `PosterAnalysisOptimised.ipynb` | Main extraction notebook |
| `review_json_bbox.py` | Streamlit review and editing app |
| `utilities.py` | JSONL maintenance utilities |
| `training_data_source.jsonl` | Main output file |
| `redo_queue.txt` | Images flagged for reprocessing |
| `removed_records.jsonl` | Records removed from the dataset |
| `failures.jsonl` | Records that failed to parse correctly |

---

## Requirements

- Python 3.10+
- CUDA GPU (tested on unified memory setup)
- vLLM serving Qwen3-VL-32B-Instruct-AWQ locally on port 8000
- Python packages: `streamlit`, `pillow`, `torch`, `openai`, `numpy`

---

## Setup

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
MAX_PARALLEL_REQUESTS = 40      # concurrent API requests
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

Failed records are written to `failures.jsonl` for inspection. Do not use the Streamlit app's Save button while the notebook is running — it will overwrite the file and lose new records.

---

## Streamlit Review App

Launch with:

```bash
streamlit run review_json_bbox.py
```

### Features

- **Three-column layout** — Elements (left), Image (centre, sticky), Style (right)
- **Bounding box overlay** — labelled E1, E2 etc. on the image
- **Line number navigation** — jump to any record by number or image name
- **Element editing** — text, role, alignment, layout, rotation, curve strength, font description, colour, bbox coordinates
- **Flag for deletion** — mark elements with 🗑️, they are removed on Save
- **Remove Record** — moves the entire record to `removed_records.jsonl`
- **Redo Queue** — 🔄 button writes the image's full path to `redo_queue.txt` for reprocessing

### Important

Do **not** hit Save while the extraction notebook is actively writing to the JSONL — this will overwrite the file with only the records loaded at app startup, losing anything appended since.

---

## Utilities

Run from the same directory as `training_data_source.jsonl`:

```bash
# Add missing alignment fields to all elements
python utilities.py migrate

# Fix double-serialised JSON fields
python utilities.py clean

# Remove duplicate records (keeps last by default)
python utilities.py dedupe
python utilities.py dedupe --keep first

# Compare image folder against JSONL, move unprocessed images to Extras_2
python utilities.py check --folder /path/to/images

# Merge multiple JSONL files
python utilities.py combine

# Add tags to records whose path contains a keyword
python utilities.py add_meta --word Oz

# Bulk replace image_path prefixes
python utilities.py change_paths --old /old/path/ --new /new/path/
```

All commands that modify the file create a timestamped `.bak` backup first.

---

## Output Format

Each line in the JSONL is one record:

```json
{
  "image": "poster.png",
  "size": [1028, 1451],
  "image_path": "/full/path/to/poster.png",
  "content": {
    "poster_style": {
      "subject": "travel advertisement for Wales",
      "typographic_strategy": "...",
      "tags": ["1930s", "art_deco", "travel", "...]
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

Bounding boxes are normalised to 0–1000 space relative to the original image dimensions. Color is RGBA with values 0.0–1.0.

---

## Notes

- Images smaller than 512×32×32 pixels are upscaled before inference to ensure accurate bbox positioning — the `size` field always stores the original dimensions
- The model runs with `temperature=0.7` and `presence_penalty=1.5` to encourage descriptive variety
- `MAX_PARALLEL_REQUESTS=40` works well for the 32B model; reduce if you see timeouts
- Records that fail JSON parsing are written to `failures.jsonl` with the raw response for manual inspection
