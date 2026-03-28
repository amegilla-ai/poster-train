import json

input_file = "training_data_source.jsonl"
palette_file = "palettes.jsonl"
output_file = "training_with_palettes.jsonl"

# Load palettes into dict
palettes = {}
with open(palette_file, "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            rec = json.loads(line)
            palettes[rec["image"]] = rec["palette"]

with open(input_file, "r", encoding="utf-8") as fin, \
     open(output_file, "w", encoding="utf-8") as fout:

    for line in fin:
        if not line.strip():
            continue

        rec = json.loads(line)
        image = rec.get("image")
        palette = palettes.get(image)

        new_rec = {}
        inserted = False

        for key, value in rec.items():
            new_rec[key] = value

            # ✅ Insert palette right after image_path
            if key == "image_path":
                new_rec["palette"] = palette
                inserted = True

        # Fallback if image_path not present
        if not inserted:
            new_rec["palette"] = palette

        fout.write(json.dumps(new_rec, ensure_ascii=False) + "\n")

print("Done")
