# Cairo Text Rendering System

A flexible text rendering system using Cairo and Pango for creating poster-style graphics with various text layouts and effects.

## Features

### Text Layouts
- **Straight**: Standard horizontal text
- **Arc**: Text curved along an arc (up or down)
- **Wavy**: Text following a sine wave pattern
- **Circle**: Text arranged in a circle
- **Vertical**: Text stacked vertically

### Text Effects
- **Shadow**: Drop shadows with blur
- **Outline**: Stroke around text
- **Gradient**: Linear or radial gradients
- **Rotation**: Global text rotation

### Font Support
- Custom font loading from local directory
- Multiple font families and styles
- Automatic font registration with fontconfig

## Setup

### Prerequisites
```bash
sudo apt install libcairo2-dev libgirepository1.0-dev python3-dev
pip install pycairo PyGObject
```

### Font Configuration

1. Place your fonts in the `font_dir/` directory:
```
font_dir/
  FontFamily1/
    Font-Regular.ttf
    Font-Bold.ttf
  FontFamily2/
    Font-Regular.ttf
```

2. Create `fonts.conf` in your project root:
```xml
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig>
  <dir>font_dir</dir>
</fontconfig>
```

3. In your code, before any imports:
```python
import os
os.environ['FONTCONFIG_FILE'] = os.path.abspath("fonts.conf")
```

**Important**: Restart your Python kernel after setting the environment variable.

## Usage

### Basic Example

```python
from render_cairo_refactored import render_poster_cairo
import json

# Load your poster data
with open('poster.json') as f:
    data = json.load(f)

# Render
render_poster_cairo(
    data,
    output_prefix="rendered",
    show_bboxes=True
)
```

### JSON Format

```json
[
  {
    "image": "output.png",
    "size": [1200, 1600],
    "content": {
      "elements": [
        {
          "text": "HELLO",
          "bbox": [50, 50, 550, 150],
          "layout": "straight",
          "font": {
            "family": "Archivo Black",
            "style": "Regular"
          },
          "font_size_ratio": 0.8,
          "rotation": 0,
          "effects": {
            "shadow": {
              "offset": [5, 5],
              "blur": 3,
              "color": [0, 0, 0],
              "alpha": 0.7
            },
            "outline": {
              "width": 3,
              "color": [1, 0, 0]
            },
            "gradient": {
              "type": "linear",
              "angle": 45,
              "stops": [
                {"offset": 0, "color": [1, 0, 0, 1]},
                {"offset": 1, "color": [0, 0, 1, 1]}
              ]
            }
          }
        }
      ]
    }
  }
]
```

### Coordinate System

- **Normalized coordinates**: Bboxes use a 0-1000 normalized coordinate system
- Format: `[x0, y0, x1, y1]` where values are 0-1000
- Automatically scaled to actual image size

### Layout Parameters

#### Straight
```json
{
  "layout": "straight",
  "font_size_ratio": 0.8
}
```
- `font_size_ratio`: Font size as fraction of bbox height (0.0-1.0)

#### Arc
```json
{
  "layout": "arc",
  "direction": "down",  // or "up"
  "sagitta_fraction": 0.3,
  "max_letter_rotation": 15
}
```
- `direction`: Arc curves "down" or "up"
- `sagitta_fraction`: Arc height as fraction of bbox height (0.0-1.0). Higher = more curved
- `max_letter_rotation`: Maximum rotation angle for edge letters in degrees

#### Wavy
```json
{
  "layout": "wavy",
  "wave_cycles": 2,
  "amplitude_fraction": 0.3
}
```
- `wave_cycles`: Number of complete sine wave cycles
- `amplitude_fraction`: Wave height as fraction of bbox height (0.0-1.0)

#### Circle
```json
{
  "layout": "circle",
  "start_angle": -90,  // degrees, -90 = top
  "spacing_factor": 0.5
}
```
- `start_angle`: Starting angle in degrees (-90 = top/12 o'clock, 0 = right/3 o'clock, 90 = bottom/6 o'clock, 180 = left/9 o'clock)
- `spacing_factor`: Character spacing multiplier (0.0-2.0). Lower = tighter spacing

#### Vertical
```json
{
  "layout": "vertical",
  "top_to_bottom": true,
  "spacing": 10
}
```
- `top_to_bottom`: Stack direction (true = top to bottom, false = bottom to top)
- `spacing`: Additional pixel spacing between characters

### Effects

#### Shadow
```json
{
  "shadow": {
    "offset": [5, 5],
    "blur": 3,
    "color": [0, 0, 0],
    "alpha": 0.7
  }
}
```

#### Outline
```json
{
  "outline": {
    "width": 3,
    "color": [1, 0, 0]
  }
}
```

#### Gradient
```json
{
  "gradient": {
    "type": "linear",  // or "radial"
    "angle": 45,  // for linear
    "center_x": 0.5,  // for radial
    "center_y": 0.5,  // for radial
    "radius": 0.8,  // for radial
    "stops": [
      {"offset": 0, "color": [1, 0, 0, 1]},
      {"offset": 1, "color": [0, 0, 1, 1]}
    ]
  }
}
```

## File Structure

```
.
├── render_cairo_refactored.py  # Main rendering engine
├── font_builder.py             # Font loading utilities
├── fonts.conf                  # Fontconfig configuration
├── font_dir/                   # Font files
│   ├── Almendra/
│   ├── Archivo_Black/
│   └── Inter/
├── test_render.json            # Example poster data
└── rendered/                   # Output directory
```

## Troubleshooting

### Fonts not loading
- Ensure `FONTCONFIG_FILE` is set before importing Cairo/Pango
- Restart your Python kernel after setting the environment variable
- Check that font files are in `font_dir/` and `fonts.conf` points to it

### Text appears as DejaVu Sans
- Font registration failed - check fontconfig setup
- Font family name mismatch - use `fc-scan` to check actual font names

### Text outside bbox
- Bboxes use normalized 0-1000 coordinates
- Check that bbox values are within 0-1000 range
- Arc/circle layouts automatically center text in bbox

## License

MIT
