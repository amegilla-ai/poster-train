import json
from pathlib import Path

WORD_TO_SEARCH = "Oz"

# Multiple tags added when word matches
TAGS_TO_ADD = [
    "australia",
    "oz",
    "aussie"
]

input_file = Path("training_data_source.jsonl")
output_file = Path("training_data_source_updated.jsonl")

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

        # content is stored as JSON string
        try:
            content = json.loads(record.get("content", "{}"))
        except json.JSONDecodeError:
            content = {}

        path = record.get("image_path", "")

        if WORD_TO_SEARCH in path:

            poster_style = content.setdefault("poster_style", {})
            tags = set(poster_style.get("tags", []))

            print(f"Matched {WORD_TO_SEARCH}")
            tags.update(TAGS_TO_ADD)

            poster_style["tags"] = sorted(tags)
            content["poster_style"] = poster_style

        record["content"] = json.dumps(content, ensure_ascii=False)
        fout.write(json.dumps(record, ensure_ascii=False) + "\n")
