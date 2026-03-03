import json, os

FILE_PATH="training_data_source.jsonl"

def load_data():
    if not os.path.exists(FILE_PATH): 
        return []
    
    valid_records = []
    with open(FILE_PATH, 'r') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()
            if not line: continue  # Skip empty lines
            
            try:
                item = json.loads(line)
                # Check if it's a dict and has the key; if not, skip or fix
                if isinstance(item, dict) and 'image' in item:
                    valid_records.append(item)
                else:
                    st.warning(f"Line {line_num} is missing 'image' key or is malformed. Skipping.")
            except json.JSONDecodeError:
                st.error(f"Line {line_num} is not valid JSON. You should check it manually.")
                
    return valid_records

if __name__ == "__main__":
    load_data()