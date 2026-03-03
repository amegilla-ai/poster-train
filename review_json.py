import streamlit as st  # <--- This must be line 1
import json
import os
from PIL import Image

# 1. CONFIGURATION
FILE_PATH = 'training_data_source.jsonl'
st.set_page_config(layout="wide", page_title="Poster Editor")

# 2. CSS FOR COMPACT TEXT
st.markdown("""
    <style>
    .stTextArea textarea, .stTextInput input { font-size: 0.85rem !important; }
    label p { font-size: 0.8rem !important; font-weight: bold !important; color: #555 !important; }
    .block-container { padding-top: 1rem !important; }
    </style>
    """, unsafe_allow_html=True)

# 3. DATA FUNCTIONS
def load_data():
    if not os.path.exists(FILE_PATH): 
        return []
    valid_records = []
    with open(FILE_PATH, 'r') as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try:
                item = json.loads(line)
                if isinstance(item, dict) and 'image' in item:
                    valid_records.append(item)
            except:
                continue
    return valid_records

def save_data(data):
    with open(FILE_PATH, 'w') as f:
        for record in data:
            f.write(json.dumps(record) + '\n')
    st.toast("Saved!")

# 4. INITIALIZE SESSION
if 'data' not in st.session_state:
    st.session_state.data = load_data()
if 'index' not in st.session_state:
    st.session_state.index = 0

data = st.session_state.data
if not data:
    st.error("No data found. Check your file.")
    st.stop()

# 5. SIDEBAR (Navigation)
with st.sidebar:
    st.title("🧭 Navigation")
    filenames = [r.get('image', 'Unknown') for r in data]
    selected_file = st.selectbox("Search", filenames, index=st.session_state.index)
    
    # Sync index with dropdown
    new_idx = filenames.index(selected_file)
    if new_idx != st.session_state.index:
        st.session_state.index = new_idx
        st.rerun()
    
    st.divider()
    st.write(f"Record {st.session_state.index + 1} of {len(data)}")

# 6. MAIN CONTENT
idx = st.session_state.index
record = data[idx]

col1, col2, col3 = st.columns([0.8, 1.2, 1.2])

with col1:
    st.caption("🖼️ IMAGE")
    if os.path.exists(record.get('image_path', '')):
        st.image(record['image_path'], use_container_width=True)
    
    with st.expander("Technical", expanded=True):
        record['total_time'] = st.number_input("Time", value=float(record.get('total_time', 0)), key=f"t_{idx}")

with col2:
    st.caption("🎨 STYLE & TAGS")
    style = record['content']['poster_style']
    style['subject'] = st.text_area("Subject", style['subject'], height=80, key=f"s_{idx}")
    style['typographic_strategy'] = st.text_area("Typography", style['typographic_strategy'], height=180, key=f"y_{idx}")
    
    tags_text = st.text_area("Tags", ", ".join(style.get('tags', [])), key=f"g_{idx}", height=100)
    style['tags'] = [t.strip() for t in tags_text.split(",") if t.strip()]

with col3:
    st.caption("📝 PROMPT & ELEMENTS")
    record['content']['image_prompt'] = st.text_area("Prompt", record['content']['image_prompt'], height=250, key=f"p_{idx}")
    
    for i, item in enumerate(record['content']['elements']):
        with st.expander(f"E{i+1}: {item['role']}", expanded=False):
            item['text'] = st.text_area("Text", item['text'], key=f"et_{idx}_{i}", height=60)
            item['role'] = st.selectbox("Role", ["headline", "footer", "annotation"], index=0, key=f"er_{idx}_{i}")
            item['bbox'] = json.loads(st.text_input("BBox", str(item['bbox']), key=f"eb_{idx}_{i}"))

# 7. FOOTER BUTTONS
st.divider()
prev_btn, save_btn, next_btn = st.columns([1, 2, 1])

if prev_btn.button("⬅️ PREV") and idx > 0:
    st.session_state.index -= 1
    st.rerun()

if next_btn.button("NEXT ➡️") and idx < len(data) - 1:
    st.session_state.index += 1
    st.rerun()

if save_btn.button("💾 SAVE CHANGES", type="primary", use_container_width=True):
    save_data(data)