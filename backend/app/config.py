

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ---- API Keys ----
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# ---- LLM Settings ----
# Free, fast, strong reasoning model available on Groq's free tier.
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
LLM_TEMPERATURE = 0  # Deterministic output -> we do NOT want the model inventing facts.

# ---- Folder paths ----
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
EXTRACTED_IMAGES_DIR = BASE_DIR / "extracted_images"
OUTPUT_DIR = BASE_DIR / "output"
PROMPTS_DIR = BASE_DIR / "prompts"

for folder in [UPLOAD_DIR, EXTRACTED_IMAGES_DIR, OUTPUT_DIR]:
    folder.mkdir(parents=True, exist_ok=True)

# ---- OCR ----
# If a PDF page has no extractable text (i.e. it's a scanned image),
# we fall back to OCR. Set to False to skip OCR entirely.
ENABLE_OCR_FALLBACK = True
