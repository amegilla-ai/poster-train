from pathlib import Path
from dataclasses import dataclass
from typing import Dict, List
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
    if family not in library:
        raise ValueError(f"Font family '{family}' not found.")

    fonts = library[family]

    for f in fonts:
        if f.style.lower() == style.lower():
            return f

    for f in fonts:
        if f.style.lower() == "regular":
            return f

    return fonts[0]

def make_font_desc(font_entry, size_px):
    desc = Pango.FontDescription()
    desc.set_family(font_entry.family)
    desc.set_weight(font_entry.weight)
    desc.set_size(int(size_px) * Pango.SCALE)
    return desc
