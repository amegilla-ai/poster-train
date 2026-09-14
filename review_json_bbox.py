import streamlit as st
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw

# 1. CONFIGURATION
FILE_PATH = 'training_data_source.jsonl'
RATINGS_PATH = Path('/home/haidij/Projects/poster-gen-qwen/data/template_ratings.jsonl')
st.set_page_config(layout="wide", page_title="Poster Editor Pro")

# --- CUSTOM CSS ---
st.markdown("""
<style>
header {visibility: hidden;}
.block-container { padding-top: 1rem; padding-bottom: 0rem; }
html, body, [class*="st-"], input, textarea, label, select, button {
    font-size: 14px !important;
}
/* Sticky image column */
div[data-testid="stHorizontalBlock"] > div:nth-child(2) {
    position: sticky;
    top: 0;
    align-self: flex-start;
}
</style>
""", unsafe_allow_html=True)

# 2. HELPERS
def rgba_to_hex(c):
    return '#%02x%02x%02x' % (int(c[0]*255), int(c[1]*255), int(c[2]*255))

def hex_to_rgba(hex_color):
    hex_color = hex_color.lstrip("#")
    return [int(hex_color[0:2],16)/255, int(hex_color[2:4],16)/255, int(hex_color[4:6],16)/255, 1.0]

# ✅ NEW: Palette display
def show_palette(palette):
    if not palette:
        st.warning("No palette available")
        return

    def color_box(label, rgba):
        if not rgba:
            return
        hex_color = rgba_to_hex(rgba)
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;margin-bottom:6px;">
                <div style="
                    width:20px;height:20px;
                    background:{hex_color};
                    border:1px solid #ccc;
                    margin-right:8px;">
                </div>
                <span style="font-size:12px;">{label}</span>
            </div>
            """,
            unsafe_allow_html=True
        )

    color_box("Primary", palette.get("primary"))
    color_box("Secondary", palette.get("secondary"))
    color_box("Accent", palette.get("accent"))
    color_box("Font (light bg)", palette.get("font_on_light"))
    color_box("Font (dark bg)", palette.get("font_on_dark"))

    st.markdown(f"**Tone:** {palette.get('background_tone', 'unknown')}")

# 3. DATA FUNCTIONS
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

def save_data():
    for ridx, record in enumerate(st.session_state.data):

        if f"subject_{ridx}" in st.session_state:
            record['content']['poster_style']['subject'] = st.session_state[f"subject_{ridx}"]
        if f"typo_{ridx}" in st.session_state:
            record['content']['poster_style']['typographic_strategy'] = st.session_state[f"typo_{ridx}"]
        if f"imgprompt_{ridx}" in st.session_state:
            record['content']['image_prompt'] = st.session_state[f"imgprompt_{ridx}"]

        elements = record['content'].get('elements', [])
        for i, item in enumerate(elements):
            for field, key in [
                ('text', f"text_{ridx}_{i}"),
                ('font_description', f"font_{ridx}_{i}"),
                ('role', f"role_{ridx}_{i}"),
                ('alignment', f"align_{ridx}_{i}"),
                ('layout', f"layout_{ridx}_{i}"),
                ('rotation', f"rot_{ridx}_{i}"),
                ('curve_strength', f"curve_{ridx}_{i}"),
                ('reading_order', f"eo_{ridx}_{i}"),
            ]:
                if key in st.session_state:
                    item[field] = st.session_state[key]

            for j, coord in enumerate(['x1', 'y1', 'x2', 'y2']):
                key = f"{coord}_{ridx}_{i}"
                if key in st.session_state:
                    item['bbox'][j] = st.session_state[key]

            color_key = f"color_{ridx}_{i}"
            if color_key in st.session_state:
                item['color'] = hex_to_rgba(st.session_state[color_key])

        record['content']['elements'] = [
            {k: v for k, v in el.items() if k != '_delete'}
            for el in elements if not el.get('_delete', False)
        ]

    with open(FILE_PATH, 'w', encoding='utf-8') as f:
        for record in st.session_state.data:
            f.write(json.dumps(record) + '\n')

    st.session_state.data = load_data()
    st.toast("✅ Saved")
    st.rerun()

def load_ratings():
    out = {}
    if not RATINGS_PATH.exists():
        return out
    with RATINGS_PATH.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            tid = d.get("id")
            rating = d.get("rating")
            if tid and rating in ("preferred", "rejected"):
                out[tid] = rating
    return out

def set_rating(image_id, rating):
    ratings = load_ratings()
    if rating in ("preferred", "rejected"):
        ratings[image_id] = rating
    else:
        ratings.pop(image_id, None)
    RATINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with RATINGS_PATH.open("w") as f:
        for tid, r in ratings.items():
            f.write(json.dumps({"id": tid, "rating": r}) + "\n")

# 4. INITIALIZE SESSION
if 'data' not in st.session_state:
    st.session_state.data = load_data()
if 'index' not in st.session_state:
    st.session_state.index = 0
if 'confirm_remove' not in st.session_state:
    st.session_state['confirm_remove'] = False
if 'ratings' not in st.session_state:
    st.session_state['ratings'] = load_ratings()

data = st.session_state.data
if not data:
    st.error("No records found in training_data_source.jsonl")
    st.stop()

idx = st.session_state.index
record = data[idx]

# 5. SIDEBAR
with st.sidebar:
    st.markdown("### ⚙️ Navigation")

    total = len(data)
    st.markdown(f"**Line {idx + 1} of {total}**")
    jump = st.number_input("Jump to line", min_value=1, max_value=total, value=idx + 1, step=1)
    if jump - 1 != idx:
        st.session_state.index = jump - 1
        st.rerun()

    st.divider()

    filenames = [r.get('image', 'Unknown') for r in data]
    sel = st.selectbox("Jump to Image", filenames, index=idx)
    if sel != filenames[idx]:
        st.session_state.index = filenames.index(sel)
        st.rerun()

    st.divider()
    img_width = st.slider("Display Width", 300, 1200, 800)
    show_bboxes = st.checkbox("Show Bounding Boxes", value=True)

# 6. MAIN LAYOUT
col3, col1, col2 = st.columns([1, 1, 1])

def go_prev():
    if st.session_state.index > 0:
        st.session_state.index -= 1

def go_next():
    if st.session_state.index < len(st.session_state.data) - 1:
        st.session_state.index += 1

# COLUMN 1 — IMAGE
with col1:
    st.markdown(f"### 🖼️ [{idx + 1}/{len(data)}] {record['image']}")

    prev_c, save_c, rate_c, next_c = st.columns([1, 2, 3, 1])
    prev_c.button("⬅️", use_container_width=True, on_click=go_prev)
    next_c.button("➡️", use_container_width=True, on_click=go_next)

    if save_c.button("💾 SAVE", type="primary", use_container_width=True):
        save_data()

    image_id = record.get('image', '')
    current_rating = st.session_state.get('ratings', {}).get(image_id, 'unrated')
    RATING_OPTIONS = ['unrated', 'preferred', 'rejected']
    picked = rate_c.radio(
        "Template rating",
        RATING_OPTIONS,
        index=RATING_OPTIONS.index(current_rating),
        key=f"rating_{idx}",
        horizontal=True,
        label_visibility="collapsed",
    )
    if picked != current_rating:
        set_rating(image_id, picked)
        st.session_state['ratings'] = load_ratings()
        st.toast(f"Rating: {picked}")
        st.rerun()

    img_path = record.get('image_path', '')
    if os.path.exists(img_path):
        img = Image.open(img_path).convert("RGB")

        if show_bboxes:
            draw = ImageDraw.Draw(img)
            for item in record['content'].get('elements', []):
                if item.get('_delete'):
                    continue
                b = item['bbox']
                W, H = img.size
                x1 = int((b[0]/1000)*W)
                y1 = int((b[1]/1000)*H)
                x2 = int((b[2]/1000)*W)
                y2 = int((b[3]/1000)*H)
                draw.rectangle([x1, y1, x2, y2], outline="red", width=3)

        st.image(img, width=img_width)

# COLUMN 2 — STYLE + PALETTE
with col2:
    st.markdown("### 🎨 Style & Tags")

    # ✅ NEW PALETTE PANEL
    st.markdown("#### 🎨 Extracted Palette")
    show_palette(record.get("palette"))
    st.markdown("---")

    style = record['content'].get('poster_style', {})
    style['subject'] = st.text_area("Subject", style.get('subject', ''), key=f"subject_{idx}")
    style['typographic_strategy'] = st.text_area("Typography Strategy", style.get('typographic_strategy', ''), key=f"typo_{idx}")
    record['content']['image_prompt'] = st.text_area("Image Prompt", record['content'].get('image_prompt', ''), key=f"imgprompt_{idx}")

# COLUMN 3 — ELEMENTS
with col3:
    st.markdown("### 🏷️ Elements")

    elements = record['content'].get('elements', [])

    COLS = [0.5, 0.35, 0.55, 0.65, 0.75, 0.75, 0.75, 0.75]
    hdel, h0, h1, h2, h3, h4, h5, h6 = st.columns(COLS)
    for hcol, lbl in zip(
        [hdel, h0, h1, h2, h3, h4, h5, h6],
        ["", "ID", "Order", "Colour", "x1", "y1", "x2", "y2"]
    ):
        hcol.markdown(f"<p style='font-size:11px;font-weight:600;color:#888;margin-bottom:0;'>{lbl}</p>", unsafe_allow_html=True)

    ROLES   = ["headline", "subheading", "header", "body", "caption", "footer", "annotation", "decorative", "label"]
    ALIGNS  = ["left", "center", "right"]
    LAYOUTS = ["straight", "curved_up", "curved_down", "arc", "diagonal", "circle", "vertical"]
    CURVES  = ["", "subtle", "moderate", "strong"]

    for i, item in enumerate(elements):

        # Show struck-through if flagged for deletion
        flagged = item.get('_delete', False)
        label_style = "color:#ff4444;text-decoration:line-through;" if flagged else "font-weight:700;"

        item['text'] = st.text_area("Text", item.get('text', ''), key=f"text_{idx}_{i}", height=70,
                                    disabled=flagged)

        c_del, c0, c1, c2, c3, c4, c5, c6 = st.columns(COLS)

        if flagged:
            if c_del.button("↩️", key=f"undel_{idx}_{i}", help="Undo delete"):
                item['_delete'] = False
                st.rerun()
        else:
            if c_del.button("🗑️", key=f"del_{idx}_{i}", help="Mark for deletion"):
                item['_delete'] = True
                st.rerun()

        c0.markdown(f"<div style='{label_style}'>E{i+1}</div>", unsafe_allow_html=True)
        item['reading_order'] = c1.number_input("order", value=int(item.get('reading_order', 0)), key=f"eo_{idx}_{i}", label_visibility="collapsed", disabled=flagged)
        picked = c2.color_picker("colour", value=rgba_to_hex(item.get('color', [0,0,0,1])), key=f"color_{idx}_{i}", label_visibility="collapsed", disabled=flagged)
        item['color'] = hex_to_rgba(picked)
        b = item.get('bbox', [0,0,0,0])
        item['bbox'] = [
            c3.number_input("x1", value=int(b[0]), key=f"x1_{idx}_{i}", label_visibility="collapsed", disabled=flagged),
            c4.number_input("y1", value=int(b[1]), key=f"y1_{idx}_{i}", label_visibility="collapsed", disabled=flagged),
            c5.number_input("x2", value=int(b[2]), key=f"x2_{idx}_{i}", label_visibility="collapsed", disabled=flagged),
            c6.number_input("y2", value=int(b[3]), key=f"y2_{idx}_{i}", label_visibility="collapsed", disabled=flagged),
        ]

        ra1, ra2 = st.columns(2)
        item['role'] = ra1.selectbox("Role", ROLES, index=ROLES.index(item['role']) if item.get('role') in ROLES else 0, key=f"role_{idx}_{i}", disabled=flagged)
        item['alignment'] = ra2.selectbox("Alignment", ALIGNS, index=ALIGNS.index(item.get('alignment','left')) if item.get('alignment') in ALIGNS else 0, key=f"align_{idx}_{i}", disabled=flagged)

        rl, rr, rc = st.columns(3)
        item['layout'] = rl.selectbox("Layout", LAYOUTS, index=LAYOUTS.index(item['layout']) if item.get('layout') in LAYOUTS else 0, key=f"layout_{idx}_{i}", disabled=flagged)
        item['rotation'] = rr.number_input("Rotation °", value=float(item.get('rotation', 0)), step=1.0, key=f"rot_{idx}_{i}", disabled=flagged)
        item['curve_strength'] = rc.selectbox("Curve", CURVES, index=CURVES.index(item.get('curve_strength','')) if item.get('curve_strength','') in CURVES else 0, key=f"curve_{idx}_{i}", disabled=flagged)

        item['font_description'] = st.text_area("Font description", item.get('font_description', ''), key=f"font_{idx}_{i}", height=70, disabled=flagged)

        st.markdown("<hr>", unsafe_allow_html=True)
