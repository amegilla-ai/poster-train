import json
import os

input_jsonl = 'training_data_source.jsonl'
output_txt = 'all_image_paths.txt'

full_paths = []

with open(input_jsonl, 'r') as f:
    for line in f:
        try:
            data = json.loads(line)
            path = data.get('image_path')
            
            if path:
                # Convert to absolute path to ensure it's the full system path
                absolute_path = os.path.abspath(path)
                full_paths.append(absolute_path)
        except (json.JSONDecodeError, KeyError):
            continue

# Save to a text file
with open(output_txt, 'w') as f:
    f.write("\n".join(full_paths))

print(f"✅ Extracted {len(full_paths)} full paths to {output_txt}")