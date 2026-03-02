import os
from pathlib import Path
from PIL import Image, ImageEnhance
from pdf2image import convert_from_path
import pillow_avif


def convert_pdf_to_pngs(pdf_path, temp_dir):
    """
    Convert PDF pages to PNG images.
    Returns list of generated PNG paths.
    """
    output_paths = []

    try:
        pages = convert_from_path(
            pdf_path,
            dpi=300,   # good for posters
        )

        for i, page in enumerate(pages):
            out_path = temp_dir / f"{pdf_path.stem}_page{i+1}.png"
            page.save(out_path, "PNG")
            output_paths.append(out_path)

    except Exception as e:
        print(f"PDF conversion failed: {pdf_path} -> {e}")

    return output_paths


def process_and_convert(
    input_folder,
    output_folder,
    min_short_side=1028,
    saturation_factor=1.0,
):

    os.makedirs(output_folder, exist_ok=True)

    temp_dir = Path(output_folder) / "_pdf_temp"
    temp_dir.mkdir(exist_ok=True)

    raster_extensions = (
        ".jpg", ".jpeg", ".png",
        ".bmp", ".webp", ".tiff", ".avif"
    )

    for filename in os.listdir(input_folder):

        input_path = Path(input_folder) / filename
        ext = input_path.suffix.lower()

        images_to_process = []

        # ✅ PDF → PNG pages
        if ext == ".pdf":
            images_to_process = convert_pdf_to_pngs(
                input_path,
                temp_dir,
            )

        elif ext in raster_extensions:
            images_to_process = [input_path]

        else:
            continue

        # ---- normal processing ----
        for img_path in images_to_process:

            output_path = (
                Path(output_folder)
                / f"{img_path.stem}.png"
            )

            try:
                with Image.open(img_path) as img:

                    img = img.convert("RGBA")
                    w, h = img.size

                    # Only downscale
                    current_short_side = min(w, h)
                    if current_short_side > min_short_side:
                        ratio = min_short_side / current_short_side
                        new_size = (
                            int(w * ratio),
                            int(h * ratio),
                        )
                        img = img.resize(
                            new_size,
                            Image.Resampling.LANCZOS,
                        )

                    # Optional saturation
                    if saturation_factor != 1.0:
                        img = ImageEnhance.Color(img).enhance(
                            saturation_factor
                        )

                    img.save(output_path, "PNG")

                    print(
                        f"Converted & Processed: "
                        f"{filename} -> {output_path.name}"
                    )

            except Exception as e:
                print(f"Error processing {img_path}: {e}")

    # cleanup temp files
    for f in temp_dir.glob("*"):
        f.unlink()
    temp_dir.rmdir()


if __name__ == "__main__":
    directory = "Modern_Graphic"

    input_dir = f"/home/haidij/Projects/poster-images4training/{directory}"
    output_dir = f"/home/haidij/Projects/poster-images4training/{directory}/ingest"
    boost_saturation=1.0

    process_and_convert(
        input_dir,
        output_dir,
        saturation_factor=1.0,
    )