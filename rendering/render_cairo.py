import os
import json
import math
import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo

from rendering.font_builder import build_font_library, get_font, make_font_desc


# -----------------------------
# DRAW FUNCTIONS
# -----------------------------

def draw_straight(cr, text, font_entry, x, y, w, h):
    print(f"Drawing straight text: '{text}' at ({x}, {y}) with size ({w}x{h}) using font '{font_entry.family}'")
    layout = PangoCairo.create_layout(cr)

    desc = make_font_desc(font_entry, int(h * 0.8))
    layout.set_font_description(desc)
    layout.set_text(text)

    tw, th = layout.get_pixel_size()

    # Shrink until it fits
    while tw > w or th > h:
        size = desc.get_size() // Pango.SCALE - 1
        if size <= 1:
            break
        desc.set_size(size * Pango.SCALE)
        layout.set_font_description(desc)
        tw, th = layout.get_pixel_size()

    cr.move_to(x + (w - tw) / 2, y + (h - th) / 2)
    PangoCairo.show_layout(cr, layout)


def draw_rotated(cr, text, font_entry, x, y, w, h, angle):
    print(f"Drawing rotated text: '{text}' at ({x}, {y}) with size ({w}x{h}), angle {angle} using font '{font_entry.family}'")
    cr.save()

    cx = x + w / 2
    cy = y + h / 2
    cr.translate(cx, cy)
    cr.rotate(-math.radians(angle))

    layout = PangoCairo.create_layout(cr)
    desc = make_font_desc(font_entry, int(min(w, h) * 0.8))
    layout.set_font_description(desc)
    layout.set_text(text)

    tw, th = layout.get_pixel_size()

    cr.move_to(-tw / 2, -th / 2)
    PangoCairo.show_layout(cr, layout)

    cr.restore()


def draw_arc_fit(cr, text, font_entry, x, y, w, h,
                 direction="down", strength="medium", max_letter_rotation=10):
    """
    Draw text along a curved arc that fits inside rectangle (x, y, w, h).

    direction:
        'down' = rainbow (letters tilt outward from center)
        'up' = smile (letters tilt inward toward center)
    strength: fraction of bbox height for arc sagitta
    max_letter_rotation: maximum tilt in degrees at the edges
    """
    print(f"Drawing arc text: '{text}' at ({x}, {y}) with size ({w}x{h}), direction {direction}, strength {strength} using font '{font_entry.family}'")
    if not text:
        return

    import math
    import gi
    gi.require_version("Pango", "1.0")
    gi.require_version("PangoCairo", "1.0")
    from gi.repository import Pango, PangoCairo

    # --- 1. Determine arc height (sagitta) ---
    strength_map = {"subtle": 0.1, "medium": 0.25, "strong": 0.4}
    sagitta_fraction = strength_map.get(strength, 0.25)
    max_sagitta = h * sagitta_fraction

    # --- 2. Prepare Pango layout and measure characters ---
    layout = PangoCairo.create_layout(cr)
    font_size = int(h * 0.3)
    desc = make_font_desc(font_entry, font_size)
    layout.set_font_description(desc)

    char_widths = []
    max_char_height = 0
    for char in text:
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()
        char_widths.append(cw)
        max_char_height = max(max_char_height, ch)
    total_text_width = sum(char_widths)

    # --- 3. Scale font if text too wide ---
    if total_text_width > w:
        scale = w / total_text_width
        font_size = max(1, int(font_size * scale))
        desc = make_font_desc(font_entry, font_size)
        layout.set_font_description(desc)
        char_widths = []
        max_char_height = 0
        for char in text:
            layout.set_text(char)
            cw, ch = layout.get_pixel_size()
            char_widths.append(cw)
            max_char_height = max(max_char_height, ch)
        total_text_width = sum(char_widths)

    # --- 4. Compute radius to fit sagitta ---
    radius = (total_text_width ** 2) / (8 * max_sagitta) + max_sagitta / 2

    # --- 5. Initial center positions ---
    center_x = x + w / 2
    sign = 1 if direction == "down" else -1
    center_y = y + radius if direction == "down" else y + h - radius

    # --- 6. Compute vertical extents & store char positions ---
    total_angle = -total_text_width / (2 * radius)
    current_angle = total_angle
    topmost = float('inf')
    bottommost = float('-inf')
    char_positions = []

    for cw in char_widths:
        theta = current_angle + cw / (2 * radius)
        px = center_x + radius * math.sin(theta)
        py = center_y - sign * radius * math.cos(theta)
        char_positions.append(px)
        top_y = py - max_char_height / 2
        bottom_y = py + max_char_height / 2
        topmost = min(topmost, top_y)
        bottommost = max(bottommost, bottom_y)
        current_angle += cw / radius

    # --- 7. Vertical shift to fit bbox ---
    if topmost < y:
        center_y += (y - topmost)
    if bottommost > y + h:
        center_y -= (bottommost - (y + h))

    # --- 8. Horizontal centering ---
    min_x = min(char_positions)
    max_x = max(char_positions)
    shift_x = (x + w/2) - (min_x + max_x)/2

    # --- 9. Draw letters with tilt ---
    total_angle = -total_text_width / (2 * radius)
    current_angle = total_angle

    for i, cw in enumerate(char_widths):
        theta = current_angle + cw / (2 * radius)
        px = center_x + radius * math.sin(theta) + shift_x
        py = center_y - sign * radius * math.cos(theta)

        # --- Tilt based on horizontal offset relative to center ---
        offset = (px - (x + w/2)) / (w/2)  # normalized -1..1
        if direction == "down":   # rainbow: outward
            rotation_radians = math.radians(max_letter_rotation) * offset
        else:  # smile: inward
            rotation_radians = -math.radians(max_letter_rotation) * offset

        cr.save()
        cr.translate(px, py)
        cr.rotate(rotation_radians)
        layout.set_text(text[i])
        cw_, ch_ = layout.get_pixel_size()
        cr.move_to(-cw_/2, -ch_/2)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

        current_angle += cw / radius




def draw_circle_text(cr, text, font_entry, x, y, w, h):
    print(f"Drawing circle text: '{text}' at ({x}, {y}) with size ({w}x{h}) using font '{font_entry.family}'")
    radius = min(w, h) / 2
    if radius == 0:
        return

    center_x = x + w / 2
    center_y = y + h / 2

    layout = PangoCairo.create_layout(cr)
    desc = make_font_desc(font_entry, int(radius * 0.3))
    layout.set_font_description(desc)

    total_angle = 0

    for char in text:
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()

        angle = cw / radius
        theta = total_angle

        px = center_x + radius * math.sin(theta)
        py = center_y - radius * math.cos(theta)

        cr.save()
        cr.translate(px, py)
        cr.rotate(theta)
        cr.move_to(-cw / 2, -ch / 2)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

        total_angle += angle


def draw_wavy(cr, text, font_entry, x, y, w, h, strength="medium"):
    """
    Draw text along a sine wave that fully fits inside rectangle (x, y, w, h).

    strength: "subtle" | "medium" | "strong" - controls wave frequency (number of waves in the bbox)
    """
    print(f"Drawing wavy text: '{text}' at ({x}, {y}) with size ({w}x{h}), strength {strength} using font '{font_entry.family}'")

    # --- 1. Setup layout and measure characters ---
    layout = PangoCairo.create_layout(cr)
    font_size = int(h * 0.7)
    desc = make_font_desc(font_entry, font_size)
    layout.set_font_description(desc)

    char_widths = []
    max_char_height = 0
    for char in text:
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()
        char_widths.append(cw)
        max_char_height = max(max_char_height, ch)

    total_text_width = sum(char_widths)

    # --- 2. Scale font if text too wide for bbox ---
    if total_text_width > w:
        scale = w / total_text_width
        font_size = max(1, int(font_size * scale))
        desc.set_size(font_size * Pango.SCALE)
        layout.set_font_description(desc)
        char_widths = []
        max_char_height = 0
        for char in text:
            layout.set_text(char)
            cw, ch = layout.get_pixel_size()
            char_widths.append(cw)
            max_char_height = max(max_char_height, ch)
        total_text_width = sum(char_widths)

    # --- 3. Compute amplitude to fill bbox vertically ---
    amplitude = (h - max_char_height) / 2
    if amplitude < 1:
        amplitude = 1  # minimal amplitude to avoid collapse

    # --- 4. Horizontal centering ---
    x_cursor = x + (w - total_text_width) / 2

    # --- 5. Wave frequency based on strength ---
    strength_map = {"subtle": 1, "medium": 2, "strong": 3}  # number of full sine cycles
    num_cycles = strength_map.get(strength, 2)

    # --- 6. Draw characters along sine wave ---
    for i, char in enumerate(text):
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()

        # compute relative x for sine function
        rel_x = (x_cursor - x) / max(w, 1)
        py = y + h / 2 + amplitude * math.sin(rel_x * 2 * math.pi * num_cycles)

        cr.save()
        cr.translate(x_cursor + cw / 2, py)
        cr.move_to(-cw / 2, -ch / 2)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

        x_cursor += cw


def draw_vertical(cr, text, font_entry, x, y, w, h, top_to_bottom=True, spacing=0):
    """
    Draw vertical text inside a rectangle (x, y, w, h).
    Letters are upright and stacked top-to-bottom or bottom-to-top.
    """
    layout = PangoCairo.create_layout(cr)
    font_size = int(h * 0.08)  # start font size (will adjust)
    desc = make_font_desc(font_entry, font_size)
    layout.set_font_description(desc)

    # Measure individual characters
    char_heights = []
    max_char_width = 0
    for char in text:
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()
        char_heights.append(ch)
        max_char_width = max(max_char_width, cw)

    total_height = sum(char_heights) + spacing * (len(text) - 1)

    # Scale down font if too tall
    if total_height > h:
        scale = h / total_height
        font_size = max(1, int(font_size * scale))
        desc = make_font_desc(font_entry, font_size)
        layout.set_font_description(desc)
        char_heights = []
        for char in text:
            layout.set_text(char)
            cw, ch = layout.get_pixel_size()
            char_heights.append(ch)
        total_height = sum(char_heights) + spacing * (len(text) - 1)

    # Starting Y to center vertically
    current_y = y + (h - total_height) / 2 if top_to_bottom else y + h - (h - total_height) / 2

    for i, char in enumerate(text):
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()
        px = x + (w - cw) / 2  # horizontal center
        py = current_y if top_to_bottom else current_y - ch

        cr.save()
        cr.translate(px, py)
        PangoCairo.show_layout(cr, layout)
        cr.restore()

        current_y += char_heights[i] + spacing if top_to_bottom else -(char_heights[i] + spacing)


# -----------------------------
# MAIN RENDER FUNCTION
# -----------------------------

def render_poster_cairo(
    poster_data,
    output_prefix="rendered",
    background_color=(0, 0, 0),
    text_color=(1, 1, 1),
    normalized_size=1000,
    output_dir="rendered/",
    show_bboxes=True,              
    bbox_color=(1, 0, 0),           
    bbox_line_width=2             
):


    os.makedirs(output_dir, exist_ok=True)

    font_library = build_font_library("font_dir/")
    print(f"Loaded {len(font_library)} font families.")

    for poster in poster_data:
        width, height = poster["size"]

        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        cr = cairo.Context(surface)

        # Background
        cr.set_source_rgb(*background_color)
        cr.rectangle(0, 0, width, height)
        cr.fill()

        #poster_json = json.loads(poster["content"])
        if isinstance(poster["content"], str):
            poster_json = json.loads(poster["content"])
        else:   
            poster_json = poster["content"]

        for element in poster_json["elements"]:

            text = element["text"]
            layout_type = element.get("layout", "straight")
            rotation = element.get("rotation", 0)
            strength = element.get("curve_strength", "subtle")

            font_info = element.get("font", {})
            family = font_info.get("family", "Archivo_Black")
            style = font_info.get("style", "Regular")

            font_entry = get_font(font_library, family, style)

            norm_x0, norm_y0, norm_x1, norm_y1 = element["bbox"]

            x1 = norm_x0 / normalized_size * width
            y1 = norm_y0 / normalized_size * height
            x2 = norm_x1 / normalized_size * width
            y2 = norm_y1 / normalized_size * height

            box_w = x2 - x1
            box_h = y2 - y1

            if show_bboxes:
                cr.save()
                cr.set_source_rgb(*bbox_color)
                cr.set_line_width(bbox_line_width)
                cr.rectangle(x1, y1, box_w, box_h)
                cr.stroke()
                cr.restore()

            cr.save()
            cr.set_source_rgb(*text_color)

            if layout_type == "straight" and rotation == 0:
                draw_straight(cr, text, font_entry, x1, y1, box_w, box_h)

            elif layout_type == "straight":
                draw_rotated(cr, text, font_entry, x1, y1, box_w, box_h, rotation)

            elif layout_type in ["curved_up", "curved_down"]:
                draw_arc_fit(
                    cr,
                    text,
                    font_entry,
                    x1,
                    y1,
                    box_w,
                    box_h,
                    direction="up" if layout_type == "curved_up" else "down",
                    strength=strength,
                )

            elif layout_type == "circle":
                draw_circle_text(cr, text, font_entry, x1, y1, box_w, box_h)

            elif layout_type == "wavy":
                draw_wavy(cr, text, font_entry, x1, y1, box_w, box_h, strength)

            elif layout_type == "vertical":
                draw_vertical(
                    cr,
                    text,
                    font_entry,
                    x1,
                    y1,
                    box_w,
                    box_h,
                    top_to_bottom=True,  # or False if you want bottom-to-top
                    spacing=2  # optional letter spacing
                )

            cr.restore()

        filename = os.path.splitext(poster["image"])[0]
        output_path = os.path.join(
            output_dir, f"{filename}_{output_prefix}.png"
        )

        surface.write_to_png(output_path)
        print(f"Saved rendered poster to {output_path}")
