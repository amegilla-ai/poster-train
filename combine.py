from pathlib import Path

# List of JSONL files you want to combine
jsonl_files = [
    "training_data.jsonl",
    "training_data_pl_updated.jsonl",
    "training_data_to-add.jsonl"
]

output_file = "combined_data.jsonl"

with open(output_file, "w", encoding="utf-8") as fout:
    for file_path in jsonl_files:
        with open(file_path, "r", encoding="utf-8") as fin:
            for line in fin:
                if line.strip():  # skip empty lines
                    fout.write(line)

print(f"Combined {len(jsonl_files)} JSONL files into {output_file}")
