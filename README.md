# PDF Size Reducer (Python)

Small CLI utility to reduce PDF size by re-encoding embedded images.

## Features
- Re-encodes image XObjects as JPEG with configurable quality
- Optionally downsamples images (longest edge)
- Preserves non-image PDF content

## Setup
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage
```bash
python pdf_reducer.py input.pdf output.pdf --quality 60 --max-dimension 1400
```

### Parameters
- `--quality` (default: `65`): JPEG quality from `20` to `95`
- `--max-dimension` (default: `1600`): longest image edge after downscaling

## Example output
```text
Original size: 5320.9 KB
Reduced size:  1812.4 KB
Saved:         3508.5 KB (65.9%)
```

## Notes
- Works best for scanned/image-heavy PDFs.
- Vector-only PDFs may not shrink much.
- Very low quality values can make text blurry.
