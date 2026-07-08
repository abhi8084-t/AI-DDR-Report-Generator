
import os
import re
from datetime import datetime
from typing import List, Dict

from app.config import (
    EXTRACTED_IMAGES_DIR,
    OUTPUT_DIR,
    ENABLE_OCR_FALLBACK,
)
from app.services.pdf_parser import extract_text_from_pdf, get_full_document_text
from app.services.image_extractor import extract_images_from_pdf, render_page_as_image
from app.services.ocr_service import ocr_image_to_text
from app.services import llm_service
from app.services.report_generator import build_ddr_report


NO_ISSUE_PHRASES = (
    "no issue",
    "no issues",
    "no action required",
    "no thermal anomalies",
    "thermal anomalies were not detected",
    "no anomalies were detected",
    "serviceable",
    "functioning properly",
    "good condition",
)

ACTION_PHRASES = (
    "repair",
    "replace",
    "install",
    "seal",
    "adjust",
    "lubricate",
    "correct",
    "investigate",
    "improve",
    "add",
    "fill",
    "consult",
    "recommend",
    "needs",
    "missing",
    "leak",
    "loose",
    "damaged",
    "deteriorated",
    "not functioning",
    "not sealed",
    "not insulated",
)

ROOT_CAUSE_RULES = (
    (
        ("leak", "valve"),
        "Possible worn valve seals or failed valve connections.",
    ),
    (
        ("reversed", "wire"),
        "Likely incorrect electrical installation or wiring connection.",
    ),
    (
        ("loose", "outlet"),
        "Likely loose mounting or loose electrical connection.",
    ),
    (
        ("garage door opener", "does not work"),
        "Possible opener motor, power supply, or control fault.",
    ),
    (
        ("not functioning", "pump"),
        "Possible pump failure, power supply issue, or control fault.",
    ),
    (
        ("thermal anomaly", "ceiling"),
        "Possible missing, displaced, or insufficient insulation.",
    ),
    (
        ("missing insulation",),
        "Possible missing or insufficient insulation.",
    ),
    (
        ("not insulated",),
        "Possible missing or insufficient insulation.",
    ),
    (
        ("not sealed", "dryer vent"),
        "Likely unsealed or poorly sealed vent connection.",
    ),
    (
        ("delaminating",),
        "Possible adhesive failure or moisture-related material separation.",
    ),
)


def _get_text_with_ocr_fallback(pdf_path: str, source_label: str) -> str:
    """
    Extracts text page by page. If a page has no text (scanned page) and
    OCR fallback is enabled, renders that page as an image and runs OCR on it.
    """
    pages_data = extract_text_from_pdf(pdf_path)

    if ENABLE_OCR_FALLBACK:
        for page in pages_data:
            if page["needs_ocr"]:
                page_image_path = render_page_as_image(
                    pdf_path, page["page_number"], str(EXTRACTED_IMAGES_DIR), source_label
                )
                ocr_text = ocr_image_to_text(page_image_path)
                page["text"] = ocr_text if ocr_text else "[NO TEXT COULD BE EXTRACTED]"

    return get_full_document_text(pages_data)


def _extract_images_with_thermal_fallback(
    pdf_path: str, output_dir: str, source_label: str
) -> List[Dict]:
    """
    Extract images from a PDF.

    For regular inspection reports: extract embedded images as-is.

    For thermal reports: thermal cameras typically render the thermal view as a
    full-page render — not as an embedded PNG/JPEG inside the PDF. So for any
    page that has NO embedded images, we render the full page as a PNG and
    include it. This ensures thermal imagery is always captured.

    Args:
        pdf_path:     path to the PDF
        output_dir:   where to save extracted images
        source_label: "inspection" or "thermal"

    Returns:
        Combined list of image dicts (embedded + page-renders for thermal)
    """
    embedded = extract_images_from_pdf(pdf_path, output_dir, source_label)

    if source_label != "thermal":
        return embedded

    # For thermal: find pages with no embedded images and render them
    import fitz
    doc = fitz.open(pdf_path)
    pages_with_embedded = {img["page_number"] for img in embedded}

    page_renders = []
    for page_index in range(len(doc)):
        page_number = page_index + 1
        if page_number not in pages_with_embedded:
            # This page has no embedded images — render the full page
            render_path = render_page_as_image(
                pdf_path, page_number, output_dir, f"{source_label}_render"
            )
            page_renders.append({
                "filename": os.path.basename(render_path),
                "path": render_path,
                "page_number": page_number,
                "source": source_label,
            })

    doc.close()
    return embedded + page_renders


def _first_match(pattern: str, text: str) -> str:
    match = re.search(pattern, text, flags=re.IGNORECASE)
    return " ".join(match.group(1).split()) if match else ""


def _extract_report_metadata(text: str) -> Dict[str, str]:
    """
    Pulls simple identity fields from the first pages. This is intentionally
    conservative: it only flags clear mismatches instead of guessing.
    """
    head = text[:6000]
    return {
        "property": _first_match(r"(?:Subject Property|Property Address|Property)\s*:\s*([^\n]+)", head),
        "client": _first_match(r"(?:Client|Customer)\s*:\s*([^\n]+)", head),
    }


def _append_note(existing: str, note: str) -> str:
    if not note:
        return existing or "Not Available"
    if not existing or existing == "Not Available":
        return note
    if note in existing:
        return existing
    return f"{existing}\n{note}"


def _build_metadata_warning(inspection_text: str, thermal_text: str) -> str:
    inspection_meta = _extract_report_metadata(inspection_text)
    thermal_meta = _extract_report_metadata(thermal_text)
    warnings = []

    inspection_property = inspection_meta.get("property")
    thermal_property = thermal_meta.get("property")
    if inspection_property and thermal_property and inspection_property.lower() != thermal_property.lower():
        warnings.append(
            "The inspection report and thermal report appear to reference different "
            f"properties ({inspection_property} vs {thermal_property}). Please verify "
            "that the uploaded PDFs belong to the same property before relying on the combined DDR."
        )

    inspection_client = inspection_meta.get("client")
    thermal_client = thermal_meta.get("client")
    if inspection_client and thermal_client and inspection_client.lower() != thermal_client.lower():
        warnings.append(
            "The client/customer names appear different across the uploaded reports "
            f"({inspection_client} vs {thermal_client})."
        )

    return " ".join(warnings)


def _looks_like_non_issue(area_entry: Dict) -> bool:
    if area_entry.get("conflict"):
        return False

    observation = str(area_entry.get("combined_observation", "")).lower()
    recommendation = str(area_entry.get("recommended_actions", "")).lower()
    severity_reason = str(area_entry.get("severity_reasoning", "")).lower()
    combined = " ".join([observation, recommendation, severity_reason])

    if any(phrase in combined for phrase in ACTION_PHRASES):
        return False

    return any(phrase in combined for phrase in NO_ISSUE_PHRASES)


def _infer_supported_root_cause(area_entry: Dict) -> str:
    current = str(area_entry.get("probable_root_cause", "")).strip()
    if current and current.lower() != "not available":
        return current

    combined = " ".join([
        str(area_entry.get("area", "")),
        str(area_entry.get("combined_observation", "")),
        str(area_entry.get("recommended_actions", "")),
    ]).lower()

    for required_terms, root_cause in ROOT_CAUSE_RULES:
        if all(term in combined for term in required_terms):
            return root_cause

    return current or "Not Available"


def _clean_ddr_content(ddr_content: Dict, inspection_text: str, thermal_text: str) -> Dict:
    """
    Final safety pass before preview/DOCX generation.

    - Keeps the Area-wise Observations section focused on actual findings.
    - Preserves "serviceable/no issue" areas in Additional Notes instead.
    - Flags clear property/client mismatches in Missing or Unclear Information.
    """
    areas = ddr_content.get("area_wise_observations", []) or []
    issue_areas = []
    non_issue_areas = []

    for area_entry in areas:
        if _looks_like_non_issue(area_entry):
            non_issue_areas.append(area_entry.get("area", "Unknown Area"))
        else:
            area_entry["probable_root_cause"] = _infer_supported_root_cause(area_entry)
            issue_areas.append(area_entry)

    ddr_content["area_wise_observations"] = issue_areas

    if non_issue_areas:
        note = (
            "No action item was reported for these areas, so they were not listed "
            "as active issues: " + ", ".join(non_issue_areas) + "."
        )
        ddr_content["additional_notes"] = _append_note(ddr_content.get("additional_notes", "Not Available"), note)

    metadata_warning = _build_metadata_warning(inspection_text, thermal_text)
    if metadata_warning:
        ddr_content["missing_or_unclear_information"] = _append_note(
            ddr_content.get("missing_or_unclear_information", "Not Available"),
            metadata_warning,
        )

    return ddr_content


def run_pipeline(inspection_pdf_path: str, thermal_pdf_path: str) -> str:
    """
    Runs the complete pipeline and returns the path to the generated .docx report.
    """

    # ---- Step 1: Extract text (with OCR fallback) ----
    inspection_text = _get_text_with_ocr_fallback(inspection_pdf_path, "inspection")
    thermal_text = _get_text_with_ocr_fallback(thermal_pdf_path, "thermal")

    # ---- Step 2: Extract images ----
    # Inspection: embedded images only
    # Thermal: embedded images + full-page renders for pages with no embedded images
    inspection_images = _extract_images_with_thermal_fallback(
        inspection_pdf_path, str(EXTRACTED_IMAGES_DIR), "inspection"
    )
    thermal_images = _extract_images_with_thermal_fallback(
        thermal_pdf_path, str(EXTRACTED_IMAGES_DIR), "thermal"
    )
    all_images = inspection_images + thermal_images

    # ---- Step 3: LLM - extract structured observations ----
    observations = llm_service.extract_and_structure(inspection_text, thermal_text)

    # ---- Step 4: LLM - merge, dedupe, conflict-check, build DDR content ----
    ddr_content = llm_service.generate_ddr_report(observations)
    ddr_content = _clean_ddr_content(ddr_content, inspection_text, thermal_text)

    # ---- Step 5: Build final DOCX report ----
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"DDR_Report_{timestamp}.docx"
    output_path = os.path.join(str(OUTPUT_DIR), output_filename)

    final_path = build_ddr_report(ddr_content, all_images, output_path)

    return final_path


def run_pipeline_with_preview(
    inspection_pdf_path: str, thermal_pdf_path: str
) -> tuple[str, dict]:
    """
    Same as run_pipeline() but also returns the raw ddr_content dict so the
    frontend can show a structured in-browser preview alongside the DOCX download.

    Returns:
        (docx_path, ddr_content_dict)
    """

    inspection_text = _get_text_with_ocr_fallback(inspection_pdf_path, "inspection")
    thermal_text = _get_text_with_ocr_fallback(thermal_pdf_path, "thermal")

    inspection_images = _extract_images_with_thermal_fallback(
        inspection_pdf_path, str(EXTRACTED_IMAGES_DIR), "inspection"
    )
    thermal_images = _extract_images_with_thermal_fallback(
        thermal_pdf_path, str(EXTRACTED_IMAGES_DIR), "thermal"
    )
    all_images = inspection_images + thermal_images

    observations = llm_service.extract_and_structure(inspection_text, thermal_text)
    ddr_content = llm_service.generate_ddr_report(observations)
    ddr_content = _clean_ddr_content(ddr_content, inspection_text, thermal_text)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"DDR_Report_{timestamp}.docx"
    output_path = os.path.join(str(OUTPUT_DIR), output_filename)

    final_path = build_ddr_report(ddr_content, all_images, output_path)

    return final_path, ddr_content


if __name__ == "__main__":
    # Quick manual test:
    #   cd backend
    #   python -m app.services.pipeline <inspection.pdf> <thermal.pdf>
    import sys

    if len(sys.argv) != 3:
        print("Usage: python -m app.services.pipeline <inspection.pdf> <thermal.pdf>")
        sys.exit(1)

    report_path = run_pipeline(sys.argv[1], sys.argv[2])
    print(f"DDR report generated at: {report_path}")
