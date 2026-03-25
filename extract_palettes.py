"""
extract_palettes.py

Extracts dominant color palettes from poster images using k-means clustering.
No LLM needed — pure pixel math.

Reads training_data_source.jsonl for image paths, outputs palettes.jsonl with:
  primary, secondary, accent, background_tone, font_on_light, font_on_dark

Usage:
  python extract_palettes.py --input training_data_source.jsonl --output palettes.jsonl
"""

import json
import argparse
import numpy as np
from pathlib import Path
from PIL import Image


def extract_palette(image_path: str, k: int = 5, sample_pixels: int = 10000) -> dict | None:
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        print(f"    Can't open: {e}")
        return None

    # Downsample for speed
    pixels = np.array(img).reshape(-1, 3).astype(np.float32)
    if len(pixels) > sample_pixels:
        idx = np.random.default_rng(42).choice(len(pixels), sample_pixels, replace=False)
        pixels = pixels[idx]

    # Simple k-means
    centers, labels = _kmeans(pixels, k)

    # Sort clusters by size (largest first = likely background)
    counts = np.bincount(labels, minlength=k)
    order = np.argsort(-counts)
    centers = centers[order]
    counts = counts[order]

    # Normalize to 0-1
    colors = [[round(c / 255.0, 2) for c in center] + [1.0] for center in centers]

    # Background = largest cluster, primary = 2nd, secondary = 3rd, accent = most saturated remaining
    bg_color = colors[0]
    primary = colors[1] if len(colors) > 1 else colors[0]
    secondary = colors[2] if len(colors) > 2 else primary
    accent = max(colors[3:] if len(colors) > 3 else colors[1:],
                 key=lambda c: max(c[:3]) - min(c[:3]))

    # Background tone from luminance
    bg_lum = 0.299 * bg_color[0] + 0.587 * bg_color[1] + 0.114 * bg_color[2]
    bg_warmth = bg_color[0] - bg_color[2]  # red minus blue
    if bg_warmth > 0.08:
        tone = "warm"
    elif bg_warmth < -0.08:
        tone = "cool"
    else:
        tone = "neutral"

    # Font colors based on contrast against background
    if bg_lum > 0.5:
        font_on_light = _pick_dark_font(colors)
        font_on_dark = [0.95, 0.95, 0.95, 1.0]
    else:
        font_on_light = [0.1, 0.1, 0.1, 1.0]
        font_on_dark = _pick_light_font(colors)

    return {
        "primary": primary,
        "secondary": secondary,
        "accent": accent,
        "background_tone": tone,
        "font_on_light": font_on_light,
        "font_on_dark": font_on_dark,
    }


def _pick_dark_font(colors: list) -> list:
    """Pick darkest color suitable for text on light backgrounds."""
    best = [0.1, 0.1, 0.1, 1.0]
    best_lum = 1.0
    for c in colors:
        lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        if lum < best_lum and lum < 0.4:
            best = [round(v, 2) for v in c]
            best_lum = lum
    return best


def _pick_light_font(colors: list) -> list:
    """Pick lightest color suitable for text on dark backgrounds."""
    best = [0.95, 0.95, 0.95, 1.0]
    best_lum = 0.0
    for c in colors:
        lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        if lum > best_lum and lum > 0.6:
            best = [round(v, 2) for v in c]
            best_lum = lum
    return best


def _kmeans(pixels: np.ndarray, k: int, max_iter: int = 20) -> tuple:
    """Minimal k-means — no sklearn dependency."""
    rng = np.random.default_rng(42)
    idx = rng.choice(len(pixels), k, replace=False)
    centers = pixels[idx].copy()

    for _ in range(max_iter):
        dists = np.linalg.norm(pixels[:, None] - centers[None, :], axis=2)
        labels = np.argmin(dists, axis=1)
        new_centers = np.array([pixels[labels == i].mean(axis=0) if np.any(labels == i) else centers[i]
                                for i in range(k)])
        if np.allclose(centers, new_centers, atol=1.0):
            break
        centers = new_centers

    return centers, labels


def main(input_path: str, output_path: str):
    records = []
    with open(input_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))

    # Load already-done
    done = set()
    out_path = Path(output_path)
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    done.add(json.loads(line)["image"])
                except (json.JSONDecodeError, KeyError):
                    pass
        print(f"Resuming — {len(done)} already done")

    out_file = open(output_path, "a", encoding="utf-8")
    success, failed = 0, 0

    for i, rec in enumerate(records, 1):
        image = rec.get("image", "")
        image_path = rec.get("image_path", "")
        if image in done or not image_path:
            continue

        print(f"  [{i}/{len(records)}] {image} ...", end=" ", flush=True)
        palette = extract_palette(image_path)
        if palette:
            out_file.write(json.dumps({"image": image, "palette": palette}, ensure_ascii=False) + "\n")
            out_file.flush()
            print("OK")
            success += 1
        else:
            print("FAILED")
            failed += 1

    out_file.close()
    print(f"\nDone — {success} extracted, {failed} failed → {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Extract palettes from poster images")
    parser.add_argument("--input", required=True, help="Path to training_data_source.jsonl")
    parser.add_argument("--output", default="palettes.jsonl", help="Output path")
    args = parser.parse_args()
    main(args.input, args.output)
