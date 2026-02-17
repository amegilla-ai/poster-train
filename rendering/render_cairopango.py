import os
import json
import math
import cairo
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Pango, PangoCairo

fontconfig_file = "fonts.conf"
os.environ['FONTCONFIG_FILE'] = fontconfig_file
print(f"Set FONTCONFIG_FILE to: {fontconfig_file}")

from rendering.font_builder import build_font_library, get_font, make_font_desc

# -----------------------------
# EFFECT HELPERS
# -----------------------------

def apply_gradient(cr, x, y, w, h, gradient_params):
    """Apply gradient fill based on parameters."""
    if not gradient_params:
        return False
    
    gtype = gradient_params.get("type", "linear")
    stops = gradient_params.get("stops", [])
    
    if gtype == "linear":
        angle = gradient_params.get("angle", 0)
        rad = math.radians(angle)
        x1, y1 = x + w/2, y + h/2
        length = math.sqrt(w**2 + h**2) / 2
        x2 = x1 + length * math.cos(rad)
        y2 = y1 + length * math.sin(rad)
        gradient = cairo.LinearGradient(x1, y1, x2, y2)
    else:  # radial
        cx = x + w * gradient_params.get("center_x", 0.5)
        cy = y + h * gradient_params.get("center_y", 0.5)
        radius = min(w, h) * gradient_params.get("radius", 0.5)
        gradient = cairo.RadialGradient(cx, cy, 0, cx, cy, radius)
    
    for stop in stops:
        gradient.add_color_stop_rgba(stop["offset"], *stop["color"])
    
    cr.set_source(gradient)
    return True


def apply_shadow(cr, layout, x_offset, y_offset, blur, color, alpha):
    """Render text shadow."""
   # print(f"[apply_shadow] offset=({x_offset},{y_offset}) blur={blur}")
    if blur > 0:
        # Simple shadow approximation (multiple passes)
        for i in range(int(blur)):
            offset = (i - blur/2) / 2
            cr.save()
            cr.set_source_rgba(*color, alpha * 0.3)
            cr.rel_move_to(x_offset + offset, y_offset + offset)
            PangoCairo.show_layout(cr, layout)
            cr.restore()
    else:
        cr.save()
        cr.set_source_rgba(*color, alpha)
        cr.rel_move_to(x_offset, y_offset)
        PangoCairo.show_layout(cr, layout)
        cr.restore()


def apply_outline(cr, layout, width, color):
    """Render text outline."""
  #  print(f"[apply_outline] width={width}")
    cr.save()
    cr.set_line_width(width)
    cr.set_source_rgb(*color)
    PangoCairo.layout_path(cr, layout)
    cr.stroke_preserve()
    cr.restore()


# -----------------------------
# LAYOUT ENGINES
# -----------------------------

def layout_straight(chars, char_metrics, x, y, w, h, params):
    """Position characters in a straight line."""
 #   print(f"[layout_straight] text={''.join(chars)}")
    total_width = sum(m["width"] for m in char_metrics)
    x_cursor = x + (w - total_width) / 2
    y_pos = y + (h - char_metrics[0]["height"]) / 2
    
    positions = []
    for metric in char_metrics:
        positions.append({
            "x": x_cursor + metric["width"] / 2,
            "y": y_pos + metric["height"] / 2,
            "rotation": 0
        })
        x_cursor += metric["width"]
    
    return positions


def layout_arc(chars, char_metrics, x, y, w, h, params):
    """Position characters along an arc."""
    direction = params.get("direction", "down")
    sagitta_fraction = params.get("sagitta_fraction", 0.25)
    max_rotation = params.get("max_letter_rotation", 10)
    
    total_width = sum(m["width"] for m in char_metrics)
    max_height = max(m["height"] for m in char_metrics)
    max_sagitta = h * sagitta_fraction
    
    radius = (total_width ** 2) / (8 * max_sagitta) + max_sagitta / 2
    center_x = x + w / 2
    sign = 1 if direction == "down" else -1
    center_y = y + radius if direction == "down" else y + h - radius
    
    total_angle = -total_width / (2 * radius)
    current_angle = total_angle
    
    positions = []
    for metric in char_metrics:
        theta = current_angle + metric["width"] / (2 * radius)
        px = center_x + radius * math.sin(theta)
        py = center_y - sign * radius * math.cos(theta)
        
        offset = (px - (x + w/2)) / (w/2) if w > 0 else 0
        rotation = math.radians(max_rotation) * offset * (1 if direction == "down" else -1)
        
        positions.append({"x": px, "y": py, "rotation": rotation})
        current_angle += metric["width"] / radius
    
    # Center text vertically in bbox
    if positions:
        min_y = min(p["y"] - max_height/2 for p in positions)
        max_y = max(p["y"] + max_height/2 for p in positions)
        text_height = max_y - min_y
        vertical_offset = (y + h/2) - (min_y + text_height/2)
        
        for p in positions:
            p["y"] += vertical_offset
    
    return positions


def layout_wavy(chars, char_metrics, x, y, w, h, params):
    """Position characters along a sine wave."""
 #   print(f"[layout_wavy] text={''.join(chars)}")
    num_cycles = params.get("wave_cycles", 2)
    amplitude_fraction = params.get("amplitude_fraction", 0.3)
    
    total_width = sum(m["width"] for m in char_metrics)
    max_height = max(m["height"] for m in char_metrics)
    amplitude = (h - max_height) / 2 * amplitude_fraction
    
    x_cursor = x + (w - total_width) / 2
    
    positions = []
    for metric in char_metrics:
        rel_x = (x_cursor - x) / max(w, 1)
        py = y + h / 2 + amplitude * math.sin(rel_x * 2 * math.pi * num_cycles)
        
        positions.append({
            "x": x_cursor + metric["width"] / 2,
            "y": py,
            "rotation": 0
        })
        x_cursor += metric["width"]
    
    return positions


def layout_circle(chars, char_metrics, x, y, w, h, params):
    """Position characters in a circle."""
 #   print(f"[layout_circle] text={''.join(chars)}")
    max_height = max(m["height"] for m in char_metrics)
    max_width = max(m["width"] for m in char_metrics)
    
    # Radius for the baseline circle
    radius = (min(w, h) / 2) - max_height
    center_x = x + w / 2
    center_y = y + h / 2
    start_angle = params.get("start_angle", -90)
    spacing_factor = params.get("spacing_factor", 0.5)  # Tighter spacing
    
    # Use average width for uniform spacing
    avg_width = sum(m["width"] for m in char_metrics) / len(char_metrics)
    
    total_angle = math.radians(start_angle)
    positions = []
    
    for metric in char_metrics:
        # Use average width with spacing factor
        angle = (avg_width * spacing_factor) / radius
        theta = total_angle
        
        # Position on the circle baseline
        baseline_x = center_x + radius * math.sin(theta)
        baseline_y = center_y - radius * math.cos(theta)
        
        # Offset by half height to center the character on the baseline
        px = baseline_x + (metric["height"] / 2) * math.sin(theta)
        py = baseline_y - (metric["height"] / 2) * math.cos(theta)
        
        positions.append({"x": px, "y": py, "rotation": theta})
        total_angle += angle
    
    # Center text in bbox (both horizontally and vertically)
    if positions:
        min_x = min(p["x"] - max_width/2 for p in positions)
        max_x = max(p["x"] + max_width/2 for p in positions)
        min_y = min(p["y"] - max_height/2 for p in positions)
        max_y = max(p["y"] + max_height/2 for p in positions)
        
        text_width = max_x - min_x
        text_height = max_y - min_y
        
        h_offset = (x + w/2) - (min_x + text_width/2)
        v_offset = (y + h/2) - (min_y + text_height/2)
        
        for p in positions:
            p["x"] += h_offset
            p["y"] += v_offset
    
    return positions


def layout_vertical(chars, char_metrics, x, y, w, h, params):
    """Position characters vertically."""
  #  print(f"[layout_vertical] text={''.join(chars)}")
    top_to_bottom = params.get("top_to_bottom", True)
    spacing = params.get("spacing", 0)
    
    total_height = sum(m["height"] for m in char_metrics) + spacing * (len(chars) - 1)
    current_y = y + (h - total_height) / 2 if top_to_bottom else y + h - (h - total_height) / 2
    
    positions = []
    for metric in char_metrics:
        py = current_y if top_to_bottom else current_y - metric["height"]
        
        positions.append({
            "x": x + w / 2,
            "y": py + metric["height"] / 2,
            "rotation": 0
        })
        current_y += (metric["height"] + spacing) if top_to_bottom else -(metric["height"] + spacing)
    
    return positions


# Layout registry
LAYOUT_ENGINES = {
    "straight": layout_straight,
    "arc": layout_arc,
    "curved_up": lambda *args: layout_arc(*args[:5], {**args[5], "direction": "up"}),
    "curved_down": lambda *args: layout_arc(*args[:5], {**args[5], "direction": "down"}),
    "wavy": layout_wavy,
    "circle": layout_circle,
    "vertical": layout_vertical,
}


# -----------------------------
# UNIFIED DRAW FUNCTION
# -----------------------------

def draw_text(cr, text, font_entry, x, y, w, h, params):
    """
    Unified text drawing with full parameter control.
    
    params = {
        "layout": "straight" | "arc" | "curved_up" | "curved_down" | "wavy" | "circle" | "vertical",
        "font_size_ratio": 0.8,  # relative to bbox height
        "rotation": 0,  # global rotation in degrees
        
        # Layout-specific
        "sagitta_fraction": 0.25,  # for arc
        "max_letter_rotation": 10,  # for arc
        "direction": "down",  # for arc
        "wave_cycles": 2,  # for wavy
        "amplitude_fraction": 0.3,  # for wavy
        "top_to_bottom": True,  # for vertical
        "spacing": 0,  # for vertical
        "start_angle": -90,  # for circle
        
        # Effects
        "effects": {
            "outline": {"width": 2, "color": (0, 0, 0)},
            "shadow": {"offset": (2, 2), "blur": 3, "color": (0, 0, 0), "alpha": 0.5},
            "gradient": {
                "type": "linear",  # or "radial"
                "angle": 45,  # for linear
                "stops": [
                    {"offset": 0, "color": (1, 0, 0, 1)},
                    {"offset": 1, "color": (0, 0, 1, 1)}
                ]
            }
        }
    }
    """
    #print(f"[draw_text] text='{text}' layout={params.get('layout')} rotation={params.get('rotation', 0)}")
    if not text:
        return
    
    layout_type = params.get("layout", "straight")
    font_size_ratio = params.get("font_size_ratio", 0.8)
    global_rotation = params.get("rotation", 0)
    effects = params.get("effects", {})
    
    # Create layout and measure characters
    layout = PangoCairo.create_layout(cr)
    font_size = int(h * font_size_ratio)
    desc = make_font_desc(font_entry, font_size)
    layout.set_font_description(desc)
    
    # Debug: Check what font Pango actually loaded
    context = layout.get_context()
    loaded_font = context.load_font(desc)
    if loaded_font:
        font_desc = loaded_font.describe()
        actual_family = font_desc.get_family()
        #print(f"[draw_text] Requested: {desc.get_family()}, Pango loaded: {actual_family}")
    
    char_metrics = []
    for char in text:
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()
        char_metrics.append({"width": cw, "height": ch})
    
    total_width = sum(m["width"] for m in char_metrics)
    
    # Scale font if needed
    if total_width > w:
        scale = w / total_width
        font_size = max(1, int(font_size * scale))
        desc = make_font_desc(font_entry, font_size)
        layout.set_font_description(desc)
        char_metrics = []
        for char in text:
            layout.set_text(char)
            cw, ch = layout.get_pixel_size()
            char_metrics.append({"width": cw, "height": ch})
    
    # Get layout engine
    layout_engine = LAYOUT_ENGINES.get(layout_type, layout_straight)
    positions = layout_engine(text, char_metrics, x, y, w, h, params)
    
    # Apply global rotation if needed
    if global_rotation != 0:
        cr.save()
        cx, cy = x + w/2, y + h/2
        print(f"[draw_text] Rotating {global_rotation}° around ({cx}, {cy})")
        cr.translate(cx, cy)
        cr.rotate(-math.radians(global_rotation))
        cr.translate(-cx, -cy)
    
    # Draw each character
    for i, char in enumerate(text):
        layout.set_text(char)
        cw, ch = layout.get_pixel_size()
        pos = positions[i]
        
        cr.save()
        cr.translate(pos["x"], pos["y"])
        cr.rotate(pos["rotation"])
        
        # Shadow
        if "shadow" in effects:
            shadow = effects["shadow"]
            cr.move_to(-cw/2, -ch/2)
            apply_shadow(
                cr, layout,
                shadow.get("offset", (2, 2))[0],
                shadow.get("offset", (2, 2))[1],
                shadow.get("blur", 0),
                shadow.get("color", (0, 0, 0)),
                shadow.get("alpha", 0.5)
            )
        
        # Outline
        if "outline" in effects:
            cr.move_to(-cw/2, -ch/2)
            outline = effects["outline"]
            apply_outline(cr, layout, outline.get("width", 2), outline.get("color", (0, 0, 0)))
        
        # Fill (gradient or solid)
        cr.move_to(-cw/2, -ch/2)
        if "gradient" in effects:
            if not apply_gradient(cr, -cw/2, -ch/2, cw, ch, effects["gradient"]):
                cr.set_source_rgb(1, 1, 1)
        
        PangoCairo.show_layout(cr, layout)
        cr.restore()
    
    if global_rotation != 0:
        cr.restore()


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
    print(f"[render_poster_cairo] Starting render, {len(poster_data)} posters")
    os.makedirs(output_dir, exist_ok=True)
    
    # Register fonts FIRST, before any Cairo operations
    font_library = build_font_library("font_dir/")
    print(f"Loaded {len(font_library)} font families.")
    
    import ctypes
    try:
        fontconfig = ctypes.CDLL("libfontconfig.so.1")
        
        # Get or create a new config
        config = fontconfig.FcConfigCreate()
        
        registered_count = 0
        for family, fonts in font_library.items():
            for font in fonts:
                result = fontconfig.FcConfigAppFontAddFile(config, str(font.path).encode('utf-8'))
                if result:
                    registered_count += 1
                else:
                    print(f"  FAILED to register: {font.path}")
        
        # Set this as the current config
        fontconfig.FcConfigSetCurrent(config)
        
        print(f"Successfully registered {registered_count} font files")
    except Exception as e:
        print(f"Warning: Could not register fonts: {e}")
    #print(font_library)
    
    for poster in poster_data:
        width, height = poster["size"]
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, width, height)
        cr = cairo.Context(surface)
        
        # Background
        cr.set_source_rgb(*background_color)
        cr.rectangle(0, 0, width, height)
        cr.fill()
        
        poster_json = json.loads(poster["content"]) if isinstance(poster["content"], str) else poster["content"]
        
        for element in poster_json["elements"]:
            try:
                text = element["text"]
                font_info = element.get("font", {})
                family = font_info.get("family", "Archivo Black")
                style = font_info.get("style", "Regular")
                print(f"[render] '{text}' using font: {family} {style}")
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
                
                # Build params from element
                params = {
                    "layout": element.get("layout", "straight"),
                    "font_size_ratio": element.get("font_size_ratio", 0.8),
                    "rotation": element.get("rotation", 0),
                    "sagitta_fraction": element.get("sagitta_fraction", 0.25),
                    "max_letter_rotation": element.get("max_letter_rotation", 10),
                    "direction": element.get("direction", "down"),
                    "vertical_offset": element.get("vertical_offset", 0),
                    "wave_cycles": element.get("wave_cycles", 2),
                    "amplitude_fraction": element.get("amplitude_fraction", 0.3),
                    "top_to_bottom": element.get("top_to_bottom", True),
                    "spacing": element.get("spacing", 0),
                    "start_angle": element.get("start_angle", -90),
                    "effects": element.get("effects", {})
                }
                
                # Backward compatibility with old "curve_strength"
                if "curve_strength" in element:
                    strength_map = {"subtle": 0.1, "medium": 0.25, "strong": 0.4}
                    params["sagitta_fraction"] = strength_map.get(element["curve_strength"], 0.25)
                
                cr.save()
                if not params["effects"].get("gradient"):
                    cr.set_source_rgb(*text_color)
                
                draw_text(cr, text, font_entry, x1, y1, box_w, box_h, params)
                cr.restore()
            except Exception as e:
                print(f"[ERROR] Failed to render element '{element.get('text', 'unknown')}': {e}")
                continue
        
        filename = os.path.splitext(poster["image"])[0]
        output_path = os.path.join(output_dir, f"{filename}_{output_prefix}.png")
        surface.write_to_png(output_path)
        print(f"Saved rendered poster to {output_path}")
