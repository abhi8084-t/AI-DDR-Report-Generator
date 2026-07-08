
import pytesseract
from PIL import Image


def _tesseract_available() -> bool:
    """Check whether the Tesseract binary is installed and accessible."""
    try:
        pytesseract.get_tesseract_version()
        return True
    except Exception:
        return False


_TESSERACT_OK = _tesseract_available()

if not _TESSERACT_OK:
    print(
        "[ocr_service] WARNING: Tesseract is not installed or not on PATH. "
        "OCR fallback is disabled. Scanned pages will be marked as unavailable. "
        "Install Tesseract from: https://github.com/UB-Mannheim/tesseract/wiki"
    )


def ocr_image_to_text(image_path: str) -> str:
    """
    Runs OCR on a single image file and returns extracted text.
    Returns an empty string (not an exception) if OCR fails or is unavailable,
    so the pipeline can continue and mark that section "Not Available".
    """
    if not _TESSERACT_OK:
        return "[OCR NOT AVAILABLE - Tesseract not installed]"

    try:
        img = Image.open(image_path)
        text = pytesseract.image_to_string(img)
        return text.strip()
    except Exception as e:
        print(f"[ocr_service] OCR failed for {image_path}: {e}")
        return ""
