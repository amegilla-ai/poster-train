import os
from pathlib import Path
from PIL import Image, ImageEnhance
import pillow_avif

def process_and_convert(input_folder, output_folder, min_short_side=1028, saturation_factor=1.0):
    if not os.path.exists(output_folder):
        os.makedirs(output_folder)

    # We can now accept more than just PNGs as inputs
    valid_extensions = ('.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff', '.avif')

    for filename in os.listdir(input_folder):
        if filename.lower().endswith(valid_extensions):
            input_path = os.path.join(input_folder, filename)
            
            # Create the output filename by swapping the extension to .png
            file_stem = Path(filename).stem
            output_path = os.path.join(output_folder, f"{file_stem}.png")

            try:
                with Image.open(input_path) as img:
                    # Force conversion to RGBA (Standard PNG format)
                    img = img.convert("RGBA")
                    w, h = img.size
                    
                    # 1. Logic: Only downscale, never upscale
                    current_short_side = min(w, h)
                    if current_short_side > min_short_side:
                        ratio = min_short_side / current_short_side
                        new_size = (int(w * ratio), int(h * ratio))
                        img = img.resize(new_size, Image.Resampling.LANCZOS)
                    
                    # 2. Optional Saturation
                    if saturation_factor != 1.0:
                        img = ImageEnhance.Color(img).enhance(saturation_factor)

                    # 3. Save explicitly as PNG
                    img.save(output_path, "PNG")
                    print(f"Converted & Processed: {filename} -> {file_stem}.png")

            except Exception as e:
                print(f"Error processing {filename}: {e}")

if __name__ == "__main__":
    input_dir = '/home/haidij/Projects/poster-images4training/Letterpress'
    output_dir = '/home/haidij/Projects/poster-images4training/Letterpress/to-process'
    boost_saturation = 1.0  # Set to 1.0 to skip saturation

    process_and_convert(input_dir, output_dir, saturation_factor=boost_saturation)