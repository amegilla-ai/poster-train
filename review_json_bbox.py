import streamlit as st
import json
import os
from PIL import Image, ImageDraw

# 1. CONFIGURATION
FILE_PATH = 'training_data_source.jsonl'
st.set_page_config(layout="wide", page_title="Poster Editor Pro")

# --- CUSTOM CSS: UNIFIED FONTS, TIGHTER LAYOUT, & COLOR CIRCLE ---
st.markdown("""
    <style>
    header {visibility: hidden;}
    .block-container { padding-top: 1rem; padding-bottom: 0rem; }
    
    /* Force ALL text (labels, inputs, buttons, sidebar) to 14px */
    html, body, [class*="st-"], input, textarea, label, select, .stMetric, button {
        font-size: 14px !important;
    }
    
    /* Tighten expander spacing */
    [data-testid="stExpander"] { margin-bottom: -10px; }
    
    /* Custom Circle for Color Preview */
    .color-circle {
        height: 18px;
        width: 18px;
        border-radius: 50%;
        display: inline-block;
        border: 1px solid #333;
        vertical-align: middle;
        margin-right: 8px;
    }
    
    /* Reduce vertical gap between label and input */
    .stTextArea div, .stTextInput div, .stNumberInput div {
        margin-top: -5px;
    }
    </style>
    """, unsafe_allow_html=True)

# 2. DATA FUNCTIONS
def load_data():
    if not os.path.exists(FILE_PATH): return []
    valid_records = []
    with open(FILE_PATH, 'r', encoding='utf-8') as f:
        for line in f:
            try:
                item = json.loads(line.strip())
                if 'image' in item: valid_records.append(item)
            except: continue
    return valid_records

def save_data(data):
    with open(FILE_PATH, 'w', encoding='utf-8') as f:
        for record in data:
            f.write(json.dumps(record) + '\n')
    st.toast("✅ Changes Saved to JSONL")

# 3. INITIALIZE SESSION
if 'data' not in st.session_state:
    st.session_state.data = load_data()
if 'index' not in st.session_state:
    st.session_state.index = 0

data = st.session_state.data
if not data:
    st.error("No records found in training_data_source.jsonl")
    st.stop()

idx = st.session_state.index
record = data[idx]

# 4. SIDEBAR
with st.sidebar:
    st.markdown("### ⚙️ Navigation")
    filenames = [r.get('image', 'Unknown') for r in data]
    sel = st.selectbox("Jump to Image", filenames, index=idx)
    if sel != filenames[idx]:
        st.session_state.index = filenames.index(sel)
        st.rerun()
    
    st.divider()
    img_width = st.slider("Display Width", 300, 1200, 800)
    show_bboxes = st.checkbox("Show Bounding Boxes", value=True)

# 5. MAIN LAYOUT (3 Columns)
col3, col2, col1 = st.columns([1, 1, 1])

# --- COLUMN 1: IMAGE & SIZE DATA ---
with col1:
    st.markdown(f"### 🖼️ {record['image']}")
    img_path = record.get('image_path', '')
    
    if os.path.exists(img_path):
        img = Image.open(img_path).convert("RGB")
        W_file, H_file = img.size
        if show_bboxes:
            draw = ImageDraw.Draw(img)
            for item in record['content'].get('elements', []):
                coords = item['bbox']
                # Scale 0-1000 norm to actual pixels
                draw.rectangle([(coords[0]/1000)*W_file, (coords[1]/1000)*H_file, 
                                (coords[2]/1000)*W_file, (coords[3]/1000)*H_file], 
                               outline="red", width=8)
        st.image(img, width=img_width)
    else:
        st.warning(f"⚠️ Image not found: {img_path}")

    st.markdown("### 📊 Technical Data")
    # Handle "size": [width, height]
    if "size" not in record or not isinstance(record["size"], list) or len(record["size"]) < 2:
        record["size"] = [0, 0]
        
    t1, t2 = st.columns(2)
    record["size"][0] = t1.number_input("Width (px)", value=int(record["size"][0]), key=f"w_{idx}")
    record["size"][1] = t1.number_input("Height (px)", value=int(record["size"][1]), key=f"h_{idx}")
    record['total_time'] = t2.number_input("LLM Time (s)", value=float(record.get('total_time', 0)), key=f"t_{idx}")
    
    if record["size"][1] > 0:
        ratio = round(record["size"][0] / record["size"][1], 2)
        t2.metric("Aspect Ratio", ratio)

# --- COLUMN 2: STYLE & TAGS ---
with col2:
    st.markdown("### 🎨 Style & Tags")
    style = record['content']['poster_style']
    
    # Expanded text areas for visibility
    style['subject'] = st.text_area("Subject", style['subject'], key=f"s_{idx}", height=180)
    style['typographic_strategy'] = st.text_area("Typography Strategy", style['typographic_strategy'], key=f"y_{idx}", height=300)
    
    tags_str = ", ".join(style.get('tags', []))
    new_tags = st.text_area("Tags (comma separated)", tags_str, key=f"g_{idx}", height=120)
    style['tags'] = [t.strip() for t in new_tags.split(",") if t.strip()]

# --- COLUMN 3: TEXT ELEMENTS ---
with col3:
    st.markdown("### 🏷️ Elements")
    record['content']['image_prompt'] = st.text_area("🖼️ Global Prompt", record['content']['image_prompt'], height=200, key=f"p_{idx}")
    
    for i, item in enumerate(record['content'].get('elements', [])):
        with st.expander(f"E{i+1}: {item.get('text', '')[:20]}...", expanded=False):
            # Text Content (Expanded)
            item['text'] = st.text_area("Text Content", item.get('text', ''), key=f"et_{idx}_{i}", height=100)
            
            # Row 1: Role and Layout
            r1c1, r1c2 = st.columns(2)
            item['role'] = r1c1.text_input("Role", item.get('role', ''), key=f"er_{idx}_{i}")
            item['layout'] = r1c2.text_input("Layout", item.get('layout', ''), key=f"el_{idx}_{i}")
            
            # Row 2: Order and Rotation (Restored)
            r2c1, r2c2 = st.columns(2)
            item['reading_order'] = r2c1.number_input("Order", value=int(item.get('reading_order', 0)), key=f"eo_{idx}_{i}")
            item['rotation'] = r2c2.number_input("Rotation", value=int(item.get('rotation', 0)), key=f"ex_{idx}_{i}")

            # Row 3: Color with Preview
            c_val = item.get('color', [0,0,0,1])
            rgba_css = f"rgba({int(c_val[0]*255)}, {int(c_val[1]*255)}, {int(c_val[2]*255)}, {c_val[3]})"
            st.markdown(f'<div class="color-circle" style="background-color: {rgba_css};"></div> <b>Color Preview</b>', unsafe_allow_html=True)
            item['color'] = json.loads(st.text_input("RGBA List", str(c_val), key=f"ec_{idx}_{i}").replace("'", '"'))
            
            # Row 4: Font Description and BBox
            item['font_description'] = st.text_area("Font Desc", item.get('font_description', ''), key=f"efd_{idx}_{i}", height=80)
            item['bbox'] = json.loads(st.text_input("BBox", str(item.get('bbox', [0,0,0,0])), key=f"eb_{idx}_{i}"))

# 6. FOOTER NAVIGATION
st.divider()
prev_c, save_c, next_c = st.columns([1, 2, 1])

if prev_c.button("⬅️ PREVIOUS", use_container_width=True) and idx > 0:
    st.session_state.index -= 1
    st.rerun()

if next_c.button("NEXT ➡️", use_container_width=True) and idx < len(data) - 1:
    st.session_state.index += 1
    st.rerun()

if save_c.button("💾 SAVE ALL CHANGES", type="primary", use_container_width=True):
    save_data(st.session_state.data)