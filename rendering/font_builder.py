from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List
import gi

gi.require_version("Pango", "1.0")
gi.require_version("PangoCairo", "1.0")

import gi
from gi.repository import Pango
# -----------------------------
# Data Model
# -----------------------------

@dataclass
class FontEntry:
    family: str
    style: str
    weight: int
    path: Path


# -----------------------------
# Style Parsing
# -----------------------------

_STYLE_MAP = {
    "thin": ("Thin", 100),
    "extralight": ("ExtraLight", 200),
    "extra_light": ("ExtraLight", 200),
    "light": ("Light", 300),
    "regular": ("Regular", 400),
    "medium": ("Medium", 500),
    "semibold": ("SemiBold", 600),
    "semi_bold": ("SemiBold", 600),
    "bold": ("Bold", 700),
    "extrabold": ("ExtraBold", 800),
    "extra_bold": ("ExtraBold", 800),
    "black": ("Black", 900),
}


def _parse_style_from_filename(filename: str):
    lower = filename.lower()

    for key, (style, weight) in _STYLE_MAP.items():
        if key in lower:
            return style, weight

    return "Regular", 400


# -----------------------------
# Build Font Library
# -----------------------------

def build_font_library(font_root: str) -> Dict[str, List[FontEntry]]:
    """
    Loads fonts from:

        font_root/
            FamilyName/
                font1.ttf
                font2.otf

    Returns:
        {
            "FamilyName": [FontEntry, FontEntry, ...]
        }
    """
    font_root = Path(font_root)
    if not font_root.exists():
        raise ValueError(f"Font directory does not exist: {font_root}")

    library: Dict[str, List[FontEntry]] = {}

    for family_dir in font_root.iterdir():
        if not family_dir.is_dir():
            continue

        family_name = family_dir.name
        entries = []

        for font_file in family_dir.rglob("*.[to]tf"):
            style, weight = _parse_style_from_filename(font_file.stem)

            entries.append(
                FontEntry(
                    family=family_name,
                    style=style,
                    weight=weight,
                    path=font_file,
                )
            )

        if entries:
            library[family_name] = entries

    return library


# -----------------------------
# Font Selection
# -----------------------------

def get_font(library, family: str, style: str = "Regular") -> FontEntry:
    """
    Select best matching font.
    Fallback order:
        1. Exact style
        2. Regular
        3. First available
    """
    # Try exact match first
    if family in library:
        fonts = library[family]
    else:
        # Try with underscores replaced by spaces or vice versa
        alt_family = family.replace(' ', '_') if ' ' in family else family.replace('_', ' ')
        if alt_family in library:
            fonts = library[alt_family]
        else:
            raise ValueError(f"Font family '{family}' not found.")

    for f in fonts:
        if f.style.lower() == style.lower():
            return f

    for f in fonts:
        if f.style.lower() == "regular":
            return f

    return fonts[0]

def make_font_desc(font_entry, size_px):
    """Create font description and load font face directly."""
    desc = Pango.FontDescription()
    
    # Try to load the font file directly using Cairo FreeType
    try:
        import ctypes
        from ctypes import c_char_p, c_void_p, POINTER
        
        # Load FreeType library
        ft = ctypes.CDLL("libfreetype.so.6")
        cairo = ctypes.CDLL("libcairo.so.2")
        
        # Create FreeType face from file
        ft_library = c_void_p()
        ft.FT_Init_FreeType(ctypes.byref(ft_library))
        
        ft_face = c_void_p()
        ft.FT_New_Face(ft_library, str(font_entry.path).encode('utf-8'), 0, ctypes.byref(ft_face))
        
        # Create Cairo font face from FreeType face
        cairo_face = cairo.cairo_ft_font_face_create_for_ft_face(ft_face, 0)
        
        # Store for later use
        font_entry._cairo_face = cairo_face
        font_entry._ft_face = ft_face
        font_entry._ft_library = ft_library
    except Exception as e:
        print(f"Warning: Could not load font directly: {e}")
    
    # Fallback to family name
    family_map = {
        'Archivo_Black': 'Archivo Black',
        'Almendra': 'Almendra',
        'Inter': 'Inter'
    }
    actual_family = family_map.get(font_entry.family, font_entry.family)
    desc.set_family(actual_family)
    desc.set_weight(font_entry.weight)
    desc.set_size(int(size_px) * Pango.SCALE)
    return desc