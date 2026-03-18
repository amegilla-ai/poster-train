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
    
    /* Kill ALL vertical gaps */
    div[data-testid="stVerticalBlock"] > div { gap: 2px !important; }
    div[data-testid="stVerticalBlockBorderWrapper"] { padding: 0 !important; }
    .stTextArea, .stTextInput, .stNumberInput, .stSelectbox, .stColorPicker {
        margin-bottom: 0 !important;
        padding-bottom: 0 !important;
        margin-top: 0 !important;
        padding-top: 0 !important;
    }
    /* Remove top padding on all collapsed-label widgets */
    div[data-testid="stNumberInput"],
    div[data-testid="stSelectbox"],
    div[data-testid="stColorPicker"],
    div[data-testid="stTextInput"],
    div[data-testid="stTextArea"] {
        padding-top: 0 !important;
        margin-top: 0 !important;
    }
    div[data-testid="stNumberInput"] > div,
    div[data-testid="stSelectbox"] > div,
    div[data-testid="stTextInput"] > div,
    div[data-testid="stTextArea"] > div {
        margin-top: 0 !important;
        padding-top: 0 !important;
    }
    /* Make number inputs same height as text inputs */
    div[data-testid="stNumberInput"] input {
        height: 38px !important;
        padding-top: 8px !important;
        padding-bottom: 8px !important;
    }
    /* Tighten horizontal column gaps too */
    div[data-testid="stHorizontalBlock"] {
        gap: 4px !important;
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
col3, col1, col2 = st.columns([1, 1, 1])

# 6. NAVIGATION CALLBACKS
def go_prev():
    if st.session_state.index > 0:
        st.session_state.index -= 1

def go_next():
    if st.session_state.index < len(st.session_state.data) - 1:
        st.session_state.index += 1

# --- COLUMN 1: IMAGE & SIZE DATA ---
with col1:
    st.markdown(f"### 🖼️ {record['image']}")
    prev_c, save_c, next_c = st.columns([1, 2, 1])
    prev_c.button("⬅️ PREVIOUS", use_container_width=True, on_click=go_prev)
    next_c.button("NEXT ➡️", use_container_width=True, on_click=go_next)
    if save_c.button("💾 SAVE ALL CHANGES", type="primary", use_container_width=True):
        save_data(st.session_state.data)
    img_path = record.get('image_path', '')
    
    if os.path.exists(img_path):
        img = Image.open(img_path).convert("RGB")
        W_file, H_file = img.size

        # ⚠️ Check JSON size vs actual file size
        if "size" in record and isinstance(record["size"], list) and len(record["size"]) >= 2:
            if record["size"][0] != W_file or record["size"][1] != H_file:
                st.warning(
                    f"⚠️ JSON size {record['size']} does not match actual image size {(W_file, H_file)}"
                )

        if show_bboxes:
            draw = ImageDraw.Draw(img)
            for item in record['content'].get('elements', []):
                coords = item['bbox']
                # Scale 0-1000 norm to actual pixels
                draw.rectangle([int((coords[0]/1000)*W_file), int((coords[1]/1000)*H_file), 
                                int((coords[2]/1000)*W_file), int((coords[3]/1000)*H_file)], 
                               outline="red", width=3)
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
    style = record['content'].get('poster_style', {})
    
    # Expanded text areas for visibility
    style['subject'] = st.text_area("Subject", style.get('subject', ''), key=f"s_{idx}", height=180)
    style['typographic_strategy'] = st.text_area("Typography Strategy", style.get('typographic_strategy', ''), key=f"y_{idx}", height=300)
    
    tags_str = ", ".join(style.get('tags', []))
    new_tags = st.text_area("Tags (comma separated)", tags_str, key=f"g_{idx}", height=120)
    style['tags'] = [t.strip() for t in new_tags.split(",") if t.strip()]

# --- COLUMN 3: TEXT ELEMENTS ---
with col3:
    st.markdown("### 🏷️ Elements")
    record['content']['image_prompt'] = st.text_area("🖼️ Global Prompt", record['content'].get('image_prompt', ''), height=200, key=f"p_{idx}")
    
    def rgba_to_hex(c):
        return '#%02x%02x%02x' % (int(c[0]*255), int(c[1]*255), int(c[2]*255))

    def hex_to_rgba(hex_color):
        hex_color = hex_color.lstrip("#")
        return [int(hex_color[0:2],16)/255, int(hex_color[2:4],16)/255, int(hex_color[4:6],16)/255, 1.0]

    ALIGNMENT_OPTIONS = ["left", "center", "right"]

    # ── Column headers (defined here so loop can reference COLS too) ──
    COLS = [0.35, 0.55, 0.65, 0.75, 0.75, 0.75, 0.75]
    h0, h1, h2, h3, h4, h5, h6 = st.columns(COLS)
    for col, label in zip([h0, h1, h2, h3, h4, h5, h6],
                          ["ID", "Order", "Colour", "x1", "y1", "x2", "y2"]):
        col.markdown(
            f"<p style='font-size:11px;font-weight:600;color:#888;margin-bottom:0;'>{label}</p>",
            unsafe_allow_html=True)

    for i, item in enumerate(record['content'].get('elements', [])):
        c_val     = item.get('color', [0, 0, 0, 1])
        hex_color = rgba_to_hex(c_val)
        b         = item.get('bbox', [0, 0, 0, 0])
        if len(b) != 4: b = [0, 0, 0, 0]
        rot       = int(item.get('rotation', 0))
        align     = item.get('alignment', 'center')
        cur_align = align if align in ALIGNMENT_OPTIONS else 'center'

        # ── ROW 1: ID | order | colour | x1 | y1 | x2 | y2 ──
        # Alignment moved to row 3 with role/layout/rotation
        c0, c1, c2, c3, c4, c5, c6 = st.columns([0.35, 0.55, 0.65, 0.75, 0.75, 0.75, 0.75])
        c0.markdown(f"<div style='font-weight:700;font-size:13px;line-height:38px;'>E{i+1}</div>",
                    unsafe_allow_html=True)
        item['reading_order'] = c1.number_input("order", value=int(item.get('reading_order', 0)),
                                                key=f"eo_{idx}_{i}", label_visibility="collapsed")
        picked        = c2.color_picker("colour", value=hex_color,
                                        key=f"color_{idx}_{i}", label_visibility="collapsed")
        item['color'] = hex_to_rgba(picked)
        x1 = c3.number_input("x1", value=int(b[0]), key=f"bx1_{idx}_{i}", label_visibility="collapsed")
        y1 = c4.number_input("y1", value=int(b[1]), key=f"by1_{idx}_{i}", label_visibility="collapsed")
        x2 = c5.number_input("x2", value=int(b[2]), key=f"bx2_{idx}_{i}", label_visibility="collapsed")
        y2 = c6.number_input("y2", value=int(b[3]), key=f"by2_{idx}_{i}", label_visibility="collapsed")
        item['bbox'] = [x1, y1, x2, y2]

        # ── ROW 2: full-width text ──
        item['text'] = st.text_area("text", str(item.get('text', '')),
                                    key=f"et_{idx}_{i}", height=68,
                                    label_visibility="collapsed", placeholder="text content")

        # ── ROW 3: role | layout | alignment | rotation — equal columns, full width ──
        r1, r2, r3, r4 = st.columns([1.2, 1.2, 1.0, 1.0])
        item['role']      = r1.text_input("role",   item.get('role', ''),   key=f"er_{idx}_{i}", label_visibility="collapsed", placeholder="role")
        item['layout']    = r2.text_input("layout", item.get('layout', ''), key=f"el_{idx}_{i}", label_visibility="collapsed", placeholder="layout")
        item['alignment'] = r3.selectbox("align", ALIGNMENT_OPTIONS,
                                         index=ALIGNMENT_OPTIONS.index(cur_align),
                                         key=f"ea_{idx}_{i}", label_visibility="collapsed")
        item['rotation']  = r4.number_input("rot", value=rot, key=f"ex_{idx}_{i}", label_visibility="collapsed")

        # ── ROW 4: full-width typography description ──
        item['font_description'] = st.text_area("font", item.get('font_description', ''),
                                                key=f"efd_{idx}_{i}", height=68,
                                                label_visibility="collapsed", placeholder="typography description")

        st.markdown("<hr style='margin:3px 0;border:none;border-top:1px solid #eee;'>",
                    unsafe_allow_html=True)

