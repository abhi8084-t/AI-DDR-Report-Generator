# DDR AI Report Generator

An AI workflow that reads a property **Inspection Report** and **Thermal Report** PDF, extracts relevant text and images, and generates a client-ready **Detailed Diagnostic Report (DDR)** as a `.docx` file.

Built for the **AI Generalist / Applied AI Builder** practical assignment.

---

## What It Does

- Extracts text from inspection and thermal PDFs.
- Uses OCR fallback for scanned pages when selectable text is missing.
- Extracts report images while filtering out logos, tiny icons, and duplicate assets.
- Uses an LLM to structure observations, merge related findings, detect conflicts, assess severity, and recommend actions.
- Places relevant images under matching area-wise observations.
- Detects clear property/client mismatches between uploaded reports and flags them in the final DDR.
- Generates a structured Microsoft Word report.

---

## Architecture

```text
Upload PDFs (Inspection + Thermal)
        |
        v
Extract Text (PyMuPDF, page by page)
        |
        v
OCR Fallback (Tesseract, only for pages with no selectable text)
        |
        v
Extract Images (PyMuPDF)
        |
        v
Filter logos/icons + remove duplicate images
        |
        v
LLM Step 1: Extract structured observations as JSON
        |
        v
LLM Step 2: Merge findings, dedupe, flag conflicts, assess severity
        |
        v
Post-processing: filter non-issues, improve supported root causes, flag property mismatch
        |
        v
Build DOCX report with matched images
        |
        v
Download final DDR
```

**LLM used:** Groq `llama-3.3-70b-versatile` through LangChain, with `temperature=0` for more deterministic output.

---

## Project Structure

```text
DDR-AI-Report_Generator/
|-- backend/
|   |-- app/
|   |   |-- main.py                  # FastAPI entry point
|   |   |-- api/routes.py            # Upload, preview, download endpoints
|   |   |-- config.py                # API keys, paths, model settings
|   |   |-- prompts/
|   |   |   |-- extract_prompt.txt   # Raw text -> observations JSON
|   |   |   `-- ddr_prompt.txt       # Observations JSON -> final DDR JSON
|   |   |-- services/
|   |   |   |-- pdf_parser.py        # PDF text extraction
|   |   |   |-- image_extractor.py   # Image extraction, filtering, dedupe
|   |   |   |-- ocr_service.py       # Tesseract OCR fallback
|   |   |   |-- llm_service.py       # Groq/LangChain calls
|   |   |   |-- pipeline.py          # End-to-end orchestration
|   |   |   `-- report_generator.py  # DOCX generation and image matching
|   |   |-- uploads/                 # Runtime uploaded PDFs
|   |   |-- extracted_images/        # Runtime extracted images
|   |   `-- output/                  # Runtime generated DOCX files
|   |-- .env.example
|   `-- requirements.txt
|-- frontend/
|   |-- app.py                       # Streamlit UI
|   `-- requirements.txt
|-- docs/                            # Screenshots / submission assets
|-- sample_reports/                  # Optional sample PDFs
|-- .gitignore
`-- README.md
```

---

## Setup & Run

### 1. Get a Groq API key

Create a free API key from:

```text
https://console.groq.com/keys
```

### 2. Install Tesseract OCR

OCR is only needed for scanned PDFs.

```bash
# Ubuntu/Debian
sudo apt-get install tesseract-ocr

# macOS
brew install tesseract
```

For Windows, install Tesseract from:

```text
https://github.com/UB-Mannheim/tesseract/wiki
```

### 3. Backend setup

```bash
cd backend
pip install -r requirements.txt

# Windows
copy .env.example .env

# macOS/Linux
cp .env.example .env
```

Edit `.env` and add your Groq key:

```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Run the backend:

```bash
uvicorn app.main:app --reload --port 8000
```

API docs:

```text
http://localhost:8000/docs
```

### 4. Frontend setup

Open a second terminal:

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

Frontend URL:

```text
http://localhost:8501
```

---

## How To Use

1. Start the FastAPI backend.
2. Start the Streamlit frontend.
3. Upload one Inspection Report PDF.
4. Upload one Thermal Report PDF.
5. Click **Generate DDR Report**.
6. Review the preview.
7. Download the generated `.docx` report.

---

## API Endpoints

```text
GET  /health
POST /generate-report
POST /generate-report-preview
GET  /download-report/{filename}
```

`/generate-report-preview` returns structured DDR JSON plus the generated DOCX filename. The frontend uses this for preview and download.

---

## Final DDR Sections

The generated report contains:

1. Property Issue Summary
2. Area-wise Observations
3. Probable Root Cause
4. Severity Assessment with reasoning
5. Recommended Actions
6. Additional Notes
7. Missing or Unclear Information

If information is not available, the system writes `Not Available`.

---

## Reliability Features

- **No fact invention:** prompts instruct the LLM to use only extracted report facts.
- **Conflict handling:** contradictory inspection/thermal findings are explicitly flagged.
- **Missing information handling:** missing or unclear details are written clearly.
- **Property mismatch detection:** if the two reports appear to reference different properties or clients, the DDR warns the user.
- **Image filtering:** tiny logos, icons, and decorative assets are skipped.
- **Duplicate image prevention:** the same image is not repeated across multiple sections.
- **Caption-based image fallback:** when issue descriptions and photos are on different pages, image page text/captions are used to improve matching.
- **DOCX image fallback:** JPEGs that `python-docx` cannot parse are converted to PNG before insertion.

---

## Design Decisions

### Why two LLM steps?

Extraction and report reasoning are different tasks. The first LLM call converts raw PDF text into structured observations. The second call merges and reasons over those observations to produce the final DDR. This makes the workflow easier to debug and more reliable.

### Why not a vision model?

The project uses a free text-based Groq model. Images are extracted mechanically with PyMuPDF and matched using page references plus caption/text fallback. A vision model could improve image understanding, but this approach keeps the stack free and reproducible.

---

## Limitations

- Image matching is heuristic-based, not true visual understanding.
- OCR quality depends on Tesseract and the scan quality.
- Severity and root cause are AI-assisted estimates and should be reviewed by a qualified professional.
- Very large PDFs may need chunking before sending text to the LLM.
- If two uploaded reports are from different properties, the system flags the mismatch but still generates a draft report for review.

---

## Future Improvements

- Add a vision-capable model for direct thermal image interpretation.
- Add a human review/editing step before final DOCX generation.
- Add automated tests for expected DDR JSON structure.
- Add batch processing for multiple properties.
- Improve property metadata extraction across more report templates.

---

## Submission Notes

For assignment submission, include:

- GitHub repository link
- Loom video link
- Project screenshots
- Sample generated DDR `.docx`
- Any live/demo link if available

Do not commit or share your `.env` file.
