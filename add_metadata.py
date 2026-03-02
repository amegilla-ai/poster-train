import json
from pathlib import Path

# Replace with the word you want to search for in the file path
WORD_TO_SEARCH = "letterpress"

input_file = Path("training_data_pl.jsonl")
output_file = Path("training_data_pl_updated.jsonl")

with input_file.open("r", encoding="utf-8") as fin, \
     output_file.open("w", encoding="utf-8") as fout:

    for line in fin:
        if not line.strip():
            continue
        
        try:
            record = json.loads(line)
        except json.JSONDecodeError as e:
            print(f"Skipping invalid line: {e}")
            continue

        # Parse the 'content' field which is itself JSON
        try:
            content = json.loads(record.get("content", "{}"))
        except json.JSONDecodeError:
            content = {}

        # Ensure poster_style and tags exist
        poster_style = content.get("poster_style", {})
        tags = poster_style.get("tags", [])
        if "letterpress" not in tags:
            tags.append("letterpress")
        poster_style["tags"] = tags
        content["poster_style"] = poster_style

        # Put it back as a string in record["content"]
        record["content"] = json.dumps(content, ensure_ascii=False)

        # Write updated record
        fout.write(json.dumps(record, ensure_ascii=False) + "\n")

print(f"Updated JSONL saved to {output_file}")
