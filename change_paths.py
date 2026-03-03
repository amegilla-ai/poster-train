import json
import os

input_file = 'training_data_source.jsonl'
output_file = 'training_data_updated.jsonl'
old_prefix = '/home/haidij/Projects/old_folder/'
new_prefix = '/home/haidij/Projects/poster-train/images/'

with open(input_file, 'r') as f_in, open(output_file, 'w') as f_out:
    for line in f_in:
        try:
            data = json.loads(line)
            if 'image_path' in data:
                # Replace the old directory with the new one
                data['image_path'] = data['image_path'].replace(old_prefix, new_prefix)
            
            f_out.write(json.dumps(data) + '\n')
        except json.JSONDecodeError:
            continue

print(f"✅ Updated paths saved to {output_file}")

Art_Deco/to_process/
Letterpress
Art_Nouveau
National_Parks_WPA
WPA/to-process
Swiss_Intl_Typography/to-process/
Bollywood/process
Travel/ingest
Oz/ingest
Modern_Graphic/ingest
