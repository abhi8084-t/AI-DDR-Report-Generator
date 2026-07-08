

import os
import re
from docx import Document
from docx.shared import Inches
from PIL import Image
from typing import List, Dict, Set, Tuple


STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "are", "was", "were",
    "has", "have", "had", "not", "does", "into", "under", "over", "area",
    "system", "section", "needs", "need", "repair", "replace", "properly",
    "issue", "issues", "home", "room", "left", "right", "side",
}


def _image_key(image: Dict) -> Tuple[str, int, str]:
    """Stable identity for preventing the same extracted image being reused."""
    return (
        image.get("source", ""),
        int(image.get("page_number", 0)),
        image.get("filename", ""),
    )


def _keywords(text: str) -> Set[str]:
    words = re.findall(r"[a-zA-Z]{3,}", text.lower())
    return {word for word in words if word not in STOPWORDS}


def _find_images_by_text(
    area_entry: Dict,
    all_images: List[Dict],
    used_image_keys: Set[Tuple[str, int, str]],
) -> List[Dict]:
    """
    Fallback for reports where defect descriptions and photos live on different
    pages. It compares area/observation keywords against image page captions.
    """
    query = " ".join([
        str(area_entry.get("area", "")),
        str(area_entry.get("combined_observation", "")),
        str(area_entry.get("recommended_actions", "")),
    ])
    query_terms = _keywords(query)
    if not query_terms:
        return []

    scored = []
    page_refs = area_entry.get("page_references", {}) or {}
    preferred_sources = {source for source, pages in page_refs.items() if pages}

    for img in all_images:
        key = _image_key(img)
        if key in used_image_keys:
            continue
        if preferred_sources and img.get("source") not in preferred_sources:
            continue

        page_terms = _keywords(str(img.get("page_text", "")))
        overlap = query_terms & page_terms
        if len(overlap) >= 2:
            scored.append((len(overlap), int(img.get("page_number", 0)), img.get("filename", ""), img))

    if not scored:
        return []

    scored.sort(key=lambda item: (-item[0], item[1], item[2]))
    return [scored[0][3]]


def _find_images_for_area(
    area_entry: Dict,
    all_images: List[Dict],
    used_image_keys: Set[Tuple[str, int, str]],
) -> List[Dict]:
    """
    Matches extracted images to an area-wise observation using page number
    + source document as the linking heuristic.

    The same image is not reused under multiple sections. This prevents a
    single page-level image from appearing repeatedly for every issue on that
    page, which is misleading in the final client report.
    """
    matched = []
    matched_keys = set()
    page_refs = area_entry.get("page_references", {}) or {}

    for source, pages in page_refs.items():
        if not pages:
            continue
        for img in all_images:
            key = _image_key(img)
            if key in used_image_keys or key in matched_keys:
                continue
            if img["source"] == source and img["page_number"] in pages:
                matched.append(img)
                matched_keys.add(key)

    if matched:
        return matched

    return _find_images_by_text(area_entry, all_images, used_image_keys)


def _docx_safe_image_path(image_path: str) -> str:
    """
    Some PDFs contain JPEGs that Pillow can read but python-docx cannot parse.
    Convert those to PNG as a fallback so evidence images are still embedded.
    """
    base, _ = os.path.splitext(image_path)
    converted_path = f"{base}_docx.png"

    if os.path.exists(converted_path):
        return converted_path

    with Image.open(image_path) as img:
        if img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGB")
        img.save(converted_path, format="PNG")

    return converted_path


def _add_picture(doc: Document, image_path: str, width=Inches(4)) -> tuple[bool, str]:
    try:
        doc.add_picture(image_path, width=width)
        return True, ""
    except Exception as original_error:
        try:
            safe_path = _docx_safe_image_path(image_path)
            doc.add_picture(safe_path, width=width)
            return True, ""
        except Exception as fallback_error:
            message = str(fallback_error) or str(original_error) or type(original_error).__name__
            return False, message


def build_ddr_report(ddr_content: dict, all_images: List[Dict], output_path: str) -> str:
    """
    Args:
        ddr_content: the structured JSON returned by llm_service.generate_ddr_report()
        all_images: combined list of extracted images from both PDFs
                    (each dict has filename, path, page_number, source)
        output_path: full path where the .docx should be saved

    Returns:
        output_path (for convenience)
    """
    doc = Document()

    # ---- Title ----
    title = doc.add_heading("Detailed Diagnostic Report (DDR)", level=0)

    # ---- 1. Property Issue Summary ----
    doc.add_heading("1. Property Issue Summary", level=1)
    doc.add_paragraph(ddr_content.get("property_issue_summary", "Not Available"))

    # ---- 2. Area-wise Observations (with images) ----
    doc.add_heading("2. Area-wise Observations", level=1)
    areas = ddr_content.get("area_wise_observations", [])
    used_image_keys = set()

    if not areas:
        doc.add_paragraph("Not Available")
    else:
        for area_entry in areas:
            area_name = area_entry.get("area", "Unknown Area")
            doc.add_heading(area_name, level=2)

            doc.add_paragraph(area_entry.get("combined_observation", "Not Available"))

            conflict = area_entry.get("conflict")
            if conflict:
                p = doc.add_paragraph()
                run = p.add_run(f"⚠ {conflict}")
                run.bold = True

            # --- Image placement ---
            matched_images = _find_images_for_area(area_entry, all_images, used_image_keys)
            if matched_images:
                for img in matched_images:
                    embedded, error = _add_picture(doc, img["path"], width=Inches(4))
                    if embedded:
                        used_image_keys.add(_image_key(img))
                        caption = doc.add_paragraph(
                            f"Figure: {img['filename']} (Source: {img['source']}, Page {img['page_number']})"
                        )
                        caption.runs[0].italic = True
                    else:
                        doc.add_paragraph(f"[Image could not be embedded: {error}]")
            else:
                doc.add_paragraph("Image Not Available")

            # --- Root cause / severity / recommendations for this area ---
            doc.add_paragraph(f"Probable Root Cause: {area_entry.get('probable_root_cause', 'Not Available')}")

            severity = area_entry.get("severity", "Not Available")
            severity_reason = area_entry.get("severity_reasoning", "Not Available")
            doc.add_paragraph(f"Severity: {severity} — {severity_reason}")

            doc.add_paragraph(f"Recommended Actions: {area_entry.get('recommended_actions', 'Not Available')}")

    # ---- 3. Probable Root Cause (consolidated) ----
    doc.add_heading("3. Probable Root Cause (Summary)", level=1)
    if areas:
        for area_entry in areas:
            doc.add_paragraph(
                f"{area_entry.get('area', 'Unknown Area')}: "
                f"{area_entry.get('probable_root_cause', 'Not Available')}"
            )
    else:
        doc.add_paragraph("Not Available")

    # ---- 4. Severity Assessment (consolidated) ----
    doc.add_heading("4. Severity Assessment", level=1)
    if areas:
        for area_entry in areas:
            doc.add_paragraph(
                f"{area_entry.get('area', 'Unknown Area')}: "
                f"{area_entry.get('severity', 'Not Available')} — "
                f"{area_entry.get('severity_reasoning', 'Not Available')}"
            )
    else:
        doc.add_paragraph("Not Available")

    # ---- 5. Recommended Actions (consolidated) ----
    doc.add_heading("5. Recommended Actions", level=1)
    if areas:
        for area_entry in areas:
            doc.add_paragraph(
                f"{area_entry.get('area', 'Unknown Area')}: "
                f"{area_entry.get('recommended_actions', 'Not Available')}"
            )
    else:
        doc.add_paragraph("Not Available")

    # ---- 6. Additional Notes ----
    doc.add_heading("6. Additional Notes", level=1)
    doc.add_paragraph(ddr_content.get("additional_notes", "Not Available"))

    # ---- 7. Missing or Unclear Information ----
    doc.add_heading("7. Missing or Unclear Information", level=1)
    doc.add_paragraph(ddr_content.get("missing_or_unclear_information", "Not Available"))

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    doc.save(output_path)
    return output_path
