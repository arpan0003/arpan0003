#!/usr/bin/env python3
"""Reduce PDF file size by re-encoding embedded images."""

from __future__ import annotations

import argparse
import io
from pathlib import Path

import pikepdf
from PIL import Image


SUPPORTED_FILTERS = {
    "/DCTDecode",  # JPEG
    "/FlateDecode",  # PNG-like
    "/JPXDecode",  # JPEG2000
}


def _open_image(pdf_image: pikepdf.PdfImage) -> Image.Image | None:
    """Extract image from a PDF stream as a Pillow Image."""
    try:
        with io.BytesIO(pdf_image.extract_to(stream=io.BytesIO()).getvalue()) as buffer:
            image = Image.open(buffer)
            image.load()
            return image.convert("RGB")
    except Exception:
        return None


def _scaled_dimensions(width: int, height: int, max_dimension: int) -> tuple[int, int]:
    if max(width, height) <= max_dimension:
        return width, height

    if width >= height:
        new_width = max_dimension
        new_height = int(height * max_dimension / width)
    else:
        new_height = max_dimension
        new_width = int(width * max_dimension / height)

    return max(new_width, 1), max(new_height, 1)


def reduce_pdf_size(
    input_path: Path,
    output_path: Path,
    image_quality: int = 65,
    max_dimension: int = 1600,
) -> tuple[int, int]:
    """Return tuple of (original_size_bytes, new_size_bytes)."""
    original_size = input_path.stat().st_size

    with pikepdf.open(input_path) as pdf:
        for page in pdf.pages:
            xobjects = page.obj.get("/Resources", {}).get("/XObject", {})
            for name, xobj in list(xobjects.items()):
                if xobj.get("/Subtype") != "/Image":
                    continue

                current_filter = xobj.get("/Filter")
                if isinstance(current_filter, pikepdf.Array):
                    filter_names = {str(x) for x in current_filter}
                else:
                    filter_names = {str(current_filter)}

                if not filter_names.intersection(SUPPORTED_FILTERS):
                    continue

                pdf_image = pikepdf.PdfImage(xobj)
                image = _open_image(pdf_image)
                if image is None:
                    continue

                new_w, new_h = _scaled_dimensions(image.width, image.height, max_dimension)
                if (new_w, new_h) != (image.width, image.height):
                    image = image.resize((new_w, new_h), Image.Resampling.LANCZOS)

                buf = io.BytesIO()
                image.save(buf, format="JPEG", quality=image_quality, optimize=True)
                jpeg_bytes = buf.getvalue()

                replacement = pikepdf.Stream(pdf, jpeg_bytes)
                replacement["/Type"] = pikepdf.Name("/XObject")
                replacement["/Subtype"] = pikepdf.Name("/Image")
                replacement["/Width"] = image.width
                replacement["/Height"] = image.height
                replacement["/ColorSpace"] = pikepdf.Name("/DeviceRGB")
                replacement["/BitsPerComponent"] = 8
                replacement["/Filter"] = pikepdf.Name("/DCTDecode")
                xobjects[name] = replacement

        pdf.save(output_path, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)

    new_size = output_path.stat().st_size
    return original_size, new_size


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Reduce PDF size by re-encoding embedded images")
    parser.add_argument("input", type=Path, help="Path to source PDF")
    parser.add_argument("output", type=Path, help="Path for reduced PDF")
    parser.add_argument("--quality", type=int, default=65, choices=range(20, 96), metavar="20-95")
    parser.add_argument(
        "--max-dimension",
        type=int,
        default=1600,
        help="Downscale images so longest edge is at most this value",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    if not args.input.exists():
        parser.error(f"Input PDF not found: {args.input}")

    original, reduced = reduce_pdf_size(args.input, args.output, args.quality, args.max_dimension)
    saved = original - reduced
    pct = (saved / original * 100) if original else 0

    print(f"Original size: {original / 1024:.1f} KB")
    print(f"Reduced size:  {reduced / 1024:.1f} KB")
    print(f"Saved:         {saved / 1024:.1f} KB ({pct:.1f}%)")


if __name__ == "__main__":
    main()
