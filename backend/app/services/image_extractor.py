

import fitz  # PyMuPDF
import hashlib
import os
from typing import List, Dict


MIN_IMAGE_WIDTH = 180
MIN_IMAGE_HEIGHT = 120
MIN_IMAGE_AREA = 45_000


def _should_keep_image(width: int, height: int) -> bool:
    """
    Filters out tiny decorative assets such as logos, icons, checkmarks, and
    footer/header marks. These are common in PDFs but are not useful evidence
    for a DDR finding.
    """
    if width < MIN_IMAGE_WIDTH or height < MIN_IMAGE_HEIGHT:
        return False
    return (width * height) >= MIN_IMAGE_AREA


def extract_images_from_pdf(pdf_path: str, output_dir: str, source_label: str) -> List[Dict]:
    """
    Extracts all embedded images from a PDF.

    Args:
        pdf_path: path to the source PDF
        output_dir: folder to save extracted images
        source_label: e.g. "inspection" or "thermal" - used in filenames
                      and later to know which document an image came from

    Returns:
        List of dicts:
        [
            {
                "filename": "inspection_page2_img1.png",
                "path": "/full/path/to/file.png",
                "page_number": 2,
                "source": "inspection"
            },
            ...
        ]
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    extracted = []
    seen_hashes = set()

    for page_index in range(len(doc)):
        page = doc[page_index]
        page_text = " ".join(page.get_text().split())
        image_list = page.get_images(full=True)

        for img_idx, img in enumerate(image_list, start=1):
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_bytes = base_image["image"]
            image_ext = base_image["ext"]
            image_width = int(base_image.get("width", 0))
            image_height = int(base_image.get("height", 0))

            if not _should_keep_image(image_width, image_height):
                continue

            image_hash = hashlib.sha256(image_bytes).hexdigest()
            if image_hash in seen_hashes:
                continue
            seen_hashes.add(image_hash)

            filename = f"{source_label}_page{page_index + 1}_img{img_idx}.{image_ext}"
            filepath = os.path.join(output_dir, filename)

            with open(filepath, "wb") as f:
                f.write(image_bytes)

            extracted.append({
                "filename": filename,
                "path": filepath,
                "page_number": page_index + 1,
                "source": source_label,
                "width": image_width,
                "height": image_height,
                "hash": image_hash,
                "page_text": page_text,
            })

    doc.close()
    return extracted


def render_page_as_image(pdf_path: str, page_number: int, output_dir: str,
                          source_label: str, dpi: int = 200) -> str:
    """
    Renders a full PDF page as an image (used for OCR fallback when a page
    has no extractable text, e.g. scanned inspection sheets).

    Returns the path to the saved page image.
    """
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    page = doc[page_number - 1]

    pix = page.get_pixmap(dpi=dpi)
    filename = f"{source_label}_page{page_number}_fullpage.png"
    filepath = os.path.join(output_dir, filename)
    pix.save(filepath)

    doc.close()
    return filepath
