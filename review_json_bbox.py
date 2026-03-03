import streamlit as st
import json
import os
from PIL import Image, ImageDraw

# 1. CONFIGURATION
FILE_PATH = 'training_data_source.jsonl'
st.set_page_config(layout="wide", page_title="Poster Editor + BBox")

# 2. DATA FUNCTIONS
def load_data():
    if not os.path.exists(FILE_PATH): return []
    valid_records = []
    with open(FILE_PATH, 'r') as f:
        for line in f:
            line = line.strip()
            if not line: continue
            try:
                item = json.loads(line)
                if isinstance(item, dict) and 'image' in item:
                    valid_records.append(item)
            except: continue
    return valid_records

def save_data(data):
    with open(FILE_PATH, 'w') as f:
        for record in data:
            f.write(json.dumps(record) + '\n')
    st.toast("File Saved!")

# 3. INITIALIZE SESSION
if 'data' not in st.session_state:
    st.session_state.data = load_data()
if 'index' not in st.session_state:
    st.session_state.index = 0

data = st.session_state.data
if not data:
    st.error("No data found.")
    st.stop()

# 4. SIDEBAR SETTINGS & NAV
with st.sidebar:
    st.title("⚙️ Controls")
    
    # Navigation
    filenames = [r.get('image', 'Unknown') for r in data]
    
    # We add a check to make sure the index is valid
    current_idx = st.session_state.index if st.session_state.index < len(filenames) else 0
    
    selected_file = st.selectbox("Jump to Image", filenames, index=current_idx)
    
    # SAFETY GATE: Only update if selected_file is not None and exists in filenames
    if selected_file and selected_file in filenames:
        new_idx = filenames.index(selected_file)
        if new_idx != st.session_state.index:
            st.session_state.index = new_idx
            st.rerun()
    
    st.divider()
    
    # UI Settings
    show_bboxes = st.checkbox("Show Bounding Boxes", value=True)
    img_width = st.slider("Image Display Width", 300, 1000, 600)
    font_size = st.slider("Font Size", 10, 18, 13)

# CSS for custom font size
st.markdown(f"<style>.stTextArea textarea, .stTextInput input {{ font-size: {font_size}px !important; }}</style>", unsafe_allow_html=True)

# 5. MAIN CONTENT
idx = st.session_state.index
record = data[idx]

col1, col2, col3 = st.columns([1.2, 1, 1])

with col1:
    st.caption(f"🖼️ {record['image']}")
    if os.path.exists(record.get('image_path', '')):
        # 1. Load the original image
        img = Image.open(record['image_path']).convert("RGB")
        W, H = img.size # Actual pixel dimensions (e.g., 2000, 3000)
        
        if show_bboxes:
            draw = ImageDraw.Draw(img)
            for item in record['content']['elements']:
                # YOUR DATA: [x1, y1, x2, y2] normalized 0-1000
                coords = item['bbox']
                
                x1_norm = coords[0] # Left
                y1_norm = coords[1] # Top
                x2_norm = coords[2] # Right
                y2_norm = coords[3] # Bottom
                
                # SCALE TO ACTUAL PIXELS
                # (norm_val / 1000) * actual_dimension
                left   = (x1_norm / 1000) * W
                top    = (y1_norm / 1000) * H
                right  = (x2_norm / 1000) * W
                bottom = (y2_norm / 1000) * H
                
                # Draw the box using the calculated pixel positions
                draw.rectangle([left, top, right, bottom], outline="red", width=10)
        
        # 2. Display the 'img' object with the boxes drawn on it
        st.image(img, width=img_width)
    
    with st.expander("Technical Data"):
        record['total_time'] = st.number_input("LLM Time", value=float(record.get('total_time', 0)), key=f"t_{idx}")

with col2:
    st.caption("🎨 STYLE & TAGS")
    style = record['content']['poster_style']
    style['subject'] = st.text_area("Subject", style['subject'], height=100, key=f"s_{idx}")
    style['typographic_strategy'] = st.text_area("Typography", style['typographic_strategy'], height=200, key=f"y_{idx}")
    
    tags_text = st.text_area("Tags", ", ".join(style.get('tags', [])), key=f"g_{idx}", height=150)
    style['tags'] = [t.strip() for t in tags_text.split(",") if t.strip()]

with col3:
    st.caption("📝 PROMPT & ELEMENTS")
    record['content']['image_prompt'] = st.text_area("Prompt", record['content']['image_prompt'], height=300, key=f"p_{idx}")
    
    for i, item in enumerate(record['content']['elements']):
        with st.expander(f"E{i+1}: {item['role']}", expanded=False):
            item['text'] = st.text_area("Text", item['text'], key=f"et_{idx}_{i}")
            item['bbox'] = json.loads(st.text_input("BBox [y1, x1, y2, x2]", str(item['bbox']), key=f"eb_{idx}_{i}"))

# 6. FOOTER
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