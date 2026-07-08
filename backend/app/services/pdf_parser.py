"""
pdf_parser.py
Extracts raw text from a PDF, page by page, using PyMuPDF.

If a page has no extractable text (i.e. it is a scanned image),
this module flags it so the pipeline can fall back to OCR.
"""

import fitz  # PyMuPDF
from typing import List, Dict


def extract_text_from_pdf(pdf_path: str) -> List[Dict]:
    """
    Returns a list of dicts, one per page:
    [
        {"page_number": 1, "text": "...", "needs_ocr": False},
        {"page_number": 2, "text": "", "needs_ocr": True},
        ...
    ]
    """
    pages_data = []
    doc = fitz.open(pdf_path)

    for page_index in range(len(doc)):
        page = doc[page_index]
        text = page.get_text().strip()

        pages_data.append({
            "page_number": page_index + 1,
            "text": text,
            "needs_ocr": len(text) == 0,  # empty text -> likely a scanned page
        })

    doc.close()
    return pages_data


def get_full_document_text(pages_data: List[Dict]) -> str:
    """
    Joins all page texts into a single string, with clear page markers.
    Useful when sending the whole document to the LLM in one call.
    """
    parts = []
    for page in pages_data:
        marker = f"\n--- PAGE {page['page_number']} ---\n"
        parts.append(marker + (page["text"] if page["text"] else "[NO TEXT EXTRACTED]"))
    return "\n".join(parts)
