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


def extract_palette(image_path: str, k: int = 8, sample_pixels: int = 10000) -> dict | None:
    try:
        img = Image.open(image_path).convert("RGB")
    except Exception as e:
        print(f"    Can't open: {e}")
        return None

    arr = np.array(img)
    h, w = arr.shape[:2]

    # --- Identify background via edge pixels (border ring ~3% of shortest side) ---
    border = max(2, int(min(h, w) * 0.03))
    edge_pixels = np.concatenate([
        arr[:border, :].reshape(-1, 3),
        arr[-border:, :].reshape(-1, 3),
        arr[:, :border].reshape(-1, 3),
        arr[:, -border:].reshape(-1, 3),
    ]).astype(np.float32)
    edge_centers, _ = _kmeans(edge_pixels, k=3, max_iter=15)
    # Background = the edge cluster with most pixels (by re-assigning full edge set)
    edge_dists = np.linalg.norm(edge_pixels[:, None] - edge_centers[None, :], axis=2)
    edge_labels = np.argmin(edge_dists, axis=1)
    edge_counts = np.bincount(edge_labels, minlength=3)
    bg_center = edge_centers[np.argmax(edge_counts)]

    # --- Sample interior pixels for the design palette ---
    pixels = arr.reshape(-1, 3).astype(np.float32)
    if len(pixels) > sample_pixels:
        idx = np.random.default_rng(42).choice(len(pixels), sample_pixels, replace=False)
        pixels = pixels[idx]

    centers, labels = _kmeans(pixels, k)

    # Sort by cluster size
    counts = np.bincount(labels, minlength=k)
    order = np.argsort(-counts)
    centers = centers[order]

    # Normalize to 0-1
    colors_raw = [[float(round(float(c) / 255.0, 2)) for c in center] + [1.0] for center in centers]

    # Deduplicate perceptually similar clusters (merge if RGB distance < 0.08)
    colors = []
    for c in colors_raw:
        if not any(sum((a - b) ** 2 for a, b in zip(c[:3], x[:3])) ** 0.5 < 0.08 for x in colors):
            colors.append(c)

    # Find which cluster is closest to the detected background
    bg_idx = int(np.argmin([
        np.linalg.norm(np.array(c[:3]) * 255 - bg_center)
        for c in colors
    ]))
    bg_color = colors[bg_idx]

    # Remaining clusters ordered by size
    design_colors = [c for i, c in enumerate(colors) if i != bg_idx]

    primary = design_colors[0] if design_colors else bg_color
    secondary = design_colors[1] if len(design_colors) > 1 else primary

    # Accent = highest saturation across design colors, excluding primary to avoid duplicate
    accent_candidates = [c for c in design_colors if c != primary] or design_colors
    accent = max(accent_candidates, key=lambda c: max(c[:3]) - min(c[:3]))

    def _color_dist(a, b):
        return sum((x - y) ** 2 for x, y in zip(a[:3], b[:3])) ** 0.5

    # Background tone — use bg_color from edge detection
    bg_warmth = bg_color[0] - bg_color[2]
    if bg_warmth > 0.08:
        tone = "warm"
    elif bg_warmth < -0.08:
        tone = "cool"
    else:
        tone = "neutral"

    # For font decisions use the dominant overall color (colors[0] = largest cluster),
    # which reflects what most of the poster looks like rather than just the edge border.
    dominant = colors[0]
    dominant_lum = 0.299 * dominant[0] + 0.587 * dominant[1] + 0.114 * dominant[2]

    # Font candidates: exclude colors too close to the dominant color
    font_candidates = [c for c in colors if _color_dist(c, dominant) > 0.15] or colors

    if dominant_lum > 0.5:
        font_on_light = _pick_dark_font(font_candidates)
        font_on_dark = [0.95, 0.95, 0.95, 1.0]
    else:
        font_on_light = [0.1, 0.1, 0.1, 1.0]
        picked = _pick_light_font(font_candidates)
        font_on_dark = picked if _color_dist(picked, dominant) > 0.15 else [0.95, 0.95, 0.95, 1.0]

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
            best = [float(round(v, 2)) for v in c]
            best_lum = lum
    return best


def _pick_light_font(colors: list) -> list:
    """Pick lightest color suitable for text on dark backgrounds."""
    best = [0.95, 0.95, 0.95, 1.0]
    best_lum = 0.0
    for c in colors:
        lum = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
        if lum > best_lum and lum > 0.6:
            best = [float(round(v, 2)) for v in c]
            best_lum = lum
    return best


def _kmeans(pixels: np.ndarray, k: int, max_iter: int = 25) -> tuple:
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
    parser.add_argument("--input", default="../data/training_data_source.jsonl", help="Path to training_data_source.jsonl")
    parser.add_argument("--output", default="../data/palettes.jsonl", help="Output path")
    args = parser.parse_args()
    main(args.input, args.output)
