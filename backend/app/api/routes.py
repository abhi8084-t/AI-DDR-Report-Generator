
import os
import shutil
import uuid
from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse

from app.config import UPLOAD_DIR
from app.services.pipeline import run_pipeline, run_pipeline_with_preview

router = APIRouter()


def _save_upload(upload_file: UploadFile, prefix: str) -> str:
    """Save an uploaded file to UPLOAD_DIR with a unique name to avoid collisions."""
    unique_id = uuid.uuid4().hex[:8]
    safe_name = f"{prefix}_{unique_id}_{upload_file.filename}"
    path = os.path.join(str(UPLOAD_DIR), safe_name)
    with open(path, "wb") as f:
        shutil.copyfileobj(upload_file.file, f)
    return path


@router.get("/health")
def health_check():
    return {"status": "ok"}


@router.post("/generate-report")
async def generate_report(
    inspection_file: UploadFile = File(...),
    thermal_file: UploadFile = File(...),
):
    """
    Accepts two PDF uploads (inspection report + thermal report),
    runs the full pipeline, and returns the generated DDR .docx file.
    """
    if not inspection_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Inspection file must be a PDF")
    if not thermal_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Thermal file must be a PDF")

    inspection_path = _save_upload(inspection_file, "inspection")
    thermal_path = _save_upload(thermal_file, "thermal")

    try:
        report_path = run_pipeline(inspection_path, thermal_path)

        return FileResponse(
            path=report_path,
            filename=os.path.basename(report_path),
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")


@router.post("/generate-report-preview")
async def generate_report_preview(
    inspection_file: UploadFile = File(...),
    thermal_file: UploadFile = File(...),
):
    """
    Same as /generate-report but returns:
    {
        "ddr_content": { ...structured DDR JSON... },
        "docx_filename": "DDR_Report_20240708_123456.docx"
    }

    The frontend uses this to show an in-browser structured preview,
    then the user can download the DOCX via /download-report/<filename>.
    """
    if not inspection_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Inspection file must be a PDF")
    if not thermal_file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Thermal file must be a PDF")

    inspection_path = _save_upload(inspection_file, "inspection")
    thermal_path = _save_upload(thermal_file, "thermal")

    try:
        report_path, ddr_content = run_pipeline_with_preview(inspection_path, thermal_path)

        return JSONResponse(content={
            "ddr_content": ddr_content,
            "docx_filename": os.path.basename(report_path),
        })

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline failed: {str(e)}")


@router.get("/download-report/{filename}")
def download_report(filename: str):
    """
    Download a previously generated DOCX report by filename.
    Used in conjunction with /generate-report-preview.
    """
    from app.config import OUTPUT_DIR

    # Sanitize: only allow filenames, no path traversal
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    report_path = os.path.join(str(OUTPUT_DIR), filename)
    if not os.path.isfile(report_path):
        raise HTTPException(status_code=404, detail="Report not found")

    return FileResponse(
        path=report_path,
        filename=filename,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
