

import streamlit as st
import requests

BACKEND_URL = "http://localhost:8000"

# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="DDR AI Report Generator",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────
# Custom CSS — premium dark theme
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Page background */
.stApp {
    background: linear-gradient(135deg, #0f0f1a 0%, #1a1a2e 50%, #16213e 100%);
    color: #e8e8f0;
}

/* Hero banner */
.hero {
    background: linear-gradient(135deg, #1e3a5f 0%, #0d2137 60%, #1a1a3e 100%);
    border: 1px solid rgba(100, 160, 255, 0.2);
    border-radius: 16px;
    padding: 2.5rem 2rem 2rem 2rem;
    margin-bottom: 2rem;
    box-shadow: 0 8px 40px rgba(0,0,0,0.4);
    text-align: center;
}
.hero h1 {
    font-size: 2.4rem;
    font-weight: 700;
    background: linear-gradient(90deg, #64b5f6, #90caf9, #e1f5fe);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.4rem;
}
.hero p {
    color: #90a4ae;
    font-size: 1rem;
    font-weight: 400;
    margin: 0;
}

/* Upload card */
.upload-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(100,160,255,0.15);
    border-radius: 12px;
    padding: 1.5rem;
    transition: border-color 0.3s;
}
.upload-card:hover {
    border-color: rgba(100,160,255,0.4);
}

/* Step indicators */
.step-row {
    display: flex;
    gap: 1rem;
    margin-bottom: 1.5rem;
    justify-content: center;
}
.step-item {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.85rem;
    color: #78909c;
}
.step-item.active {
    color: #64b5f6;
    font-weight: 600;
}
.step-circle {
    width: 28px; height: 28px;
    border-radius: 50%;
    background: rgba(100,160,255,0.1);
    border: 1px solid rgba(100,160,255,0.3);
    display: flex; align-items: center; justify-content: center;
    font-size: 0.75rem; font-weight: 700; color: #78909c;
}
.step-circle.active {
    background: #1565c0;
    border-color: #64b5f6;
    color: #e3f2fd;
}
.step-line {
    flex: 1; height: 1px;
    background: rgba(100,160,255,0.15);
    align-self: center;
    max-width: 60px;
}

/* Severity badges */
.badge-high {
    background: #b71c1c; color: #ffcdd2;
    padding: 2px 10px; border-radius: 20px;
    font-size: 0.78rem; font-weight: 600;
}
.badge-medium {
    background: #e65100; color: #ffe0b2;
    padding: 2px 10px; border-radius: 20px;
    font-size: 0.78rem; font-weight: 600;
}
.badge-low {
    background: #1b5e20; color: #c8e6c9;
    padding: 2px 10px; border-radius: 20px;
    font-size: 0.78rem; font-weight: 600;
}

/* Section card */
.section-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(100,160,255,0.12);
    border-radius: 10px;
    padding: 1.2rem 1.4rem;
    margin-bottom: 1rem;
}
.section-title {
    font-size: 0.8rem;
    font-weight: 600;
    color: #64b5f6;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.4rem;
}

/* Conflict warning */
.conflict-box {
    background: rgba(255, 160, 0, 0.1);
    border-left: 3px solid #ffa000;
    border-radius: 4px;
    padding: 0.6rem 0.8rem;
    margin: 0.5rem 0;
    font-size: 0.88rem;
    color: #ffe082;
}

/* Download button override */
.stDownloadButton > button {
    background: linear-gradient(135deg, #1565c0, #0d47a1) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.6rem 1.4rem !important;
    transition: all 0.2s !important;
}
.stDownloadButton > button:hover {
    background: linear-gradient(135deg, #1976d2, #1565c0) !important;
    box-shadow: 0 4px 20px rgba(21,101,192,0.4) !important;
}

/* Primary button */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #1565c0 0%, #0d47a1 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    padding: 0.7rem 2rem !important;
    transition: all 0.2s ease !important;
    box-shadow: 0 4px 15px rgba(21,101,192,0.3) !important;
}
.stButton > button[kind="primary"]:hover {
    box-shadow: 0 6px 25px rgba(21,101,192,0.5) !important;
    transform: translateY(-1px) !important;
}

/* Divider */
hr {
    border-color: rgba(100,160,255,0.12) !important;
}

/* Metric styling */
.metric-row {
    display: flex; gap: 1rem; margin: 1rem 0;
}
.metric-box {
    flex: 1;
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(100,160,255,0.15);
    border-radius: 10px;
    padding: 1rem;
    text-align: center;
}
.metric-num {
    font-size: 1.8rem; font-weight: 700; color: #64b5f6;
}
.metric-label {
    font-size: 0.78rem; color: #78909c; margin-top: 2px;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Hero
# ─────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <h1> DDR AI Report Generator</h1>
    <p>Upload inspection & thermal PDFs → AI extracts, merges, and generates a client-ready Detailed Diagnostic Report</p>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Step indicator
# ─────────────────────────────────────────────
st.markdown("""
<div class="step-row">
    <div class="step-item active">
        <div class="step-circle active">1</div>Upload PDFs
    </div>
    <div class="step-line"></div>
    <div class="step-item">
        <div class="step-circle">2</div>AI Analysis
    </div>
    <div class="step-line"></div>
    <div class="step-item">
        <div class="step-circle">3</div>Preview Report
    </div>
    <div class="step-line"></div>
    <div class="step-item">
        <div class="step-circle">4</div>Download DOCX
    </div>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# Upload section
# ─────────────────────────────────────────────
col1, col2 = st.columns(2, gap="large")

with col1:
    st.markdown('<div class="upload-card">', unsafe_allow_html=True)
    st.markdown('<h5 style="color:#ffffff;">📄 Inspection Report</h5>', unsafe_allow_html=True)
    inspection_file = st.file_uploader(
        "Upload Inspection Report (PDF)",
        type=["pdf"],
        key="inspection",
        label_visibility="collapsed",
    )
    if inspection_file:
        st.success(f"✅ {inspection_file.name} ({inspection_file.size // 1024} KB)")
    else:
        st.markdown(
            '<p style="color:#ffffff;font-size:0.875rem;margin:0;">Site observations, issue descriptions, and field notes</p>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

with col2:
    st.markdown('<div class="upload-card">', unsafe_allow_html=True)
    st.markdown('<h5 style="color:#ffffff;">🌡️ Thermal Report</h5>', unsafe_allow_html=True)
    thermal_file = st.file_uploader(
        "Upload Thermal Report (PDF)",
        type=["pdf"],
        key="thermal",
        label_visibility="collapsed",
    )
    if thermal_file:
        st.success(f"✅ {thermal_file.name} ({thermal_file.size // 1024} KB)")
    else:
        st.markdown(
            '<p style="color:#ffffff;font-size:0.875rem;margin:0;">Temperature readings, thermal camera images, and heat maps</p>',
            unsafe_allow_html=True,
        )
    st.markdown('</div>', unsafe_allow_html=True)

st.markdown("")

# ─────────────────────────────────────────────
# Generate button
# ─────────────────────────────────────────────
_, btn_col, _ = st.columns([1, 2, 1])
with btn_col:
    generate_clicked = st.button(
        "🚀 Generate DDR Report",
        type="primary",
        use_container_width=True,
        disabled=(not inspection_file or not thermal_file),
    )

if not inspection_file or not thermal_file:
    st.markdown(
        '<p style="color:#ffffff;font-size:0.875rem;">⬆️ Please upload both PDFs to enable report generation.</p>',
        unsafe_allow_html=True,
    )

st.divider()

# ─────────────────────────────────────────────
# Pipeline execution
# ─────────────────────────────────────────────
if generate_clicked and inspection_file and thermal_file:

    progress_placeholder = st.empty()

    with progress_placeholder.container():
        st.markdown("### ⚙️ Processing...")
        prog = st.progress(0, text="Uploading documents...")

    try:
        files = {
            "inspection_file": (inspection_file.name, inspection_file.getvalue(), "application/pdf"),
            "thermal_file": (thermal_file.name, thermal_file.getvalue(), "application/pdf"),
        }

        prog.progress(15, text="📄 Extracting text from PDFs...")
        # Small visual delay for UX
        import time
        time.sleep(0.4)

        prog.progress(30, text="🖼️ Extracting images...")
        time.sleep(0.3)

        prog.progress(50, text="🤖 AI analysing observations (Step 1/2)...")

        response = requests.post(
            f"{BACKEND_URL}/generate-report-preview",
            files=files,
            timeout=300,
        )

        prog.progress(85, text="📝 Building DOCX report...")
        time.sleep(0.3)
        prog.progress(100, text="✅ Done!")
        time.sleep(0.5)

    except requests.exceptions.ConnectionError:
        progress_placeholder.empty()
        st.error(
            "❌ Could not connect to the backend. Make sure it's running:\n\n"
            "`cd backend && uvicorn app.main:app --reload --port 8000`"
        )
        st.stop()
    except Exception as e:
        progress_placeholder.empty()
        st.error(f"❌ Something went wrong: {e}")
        st.stop()

    progress_placeholder.empty()

    # ── Handle response ──────────────────────────────────────────
    if response.status_code != 200:
        st.error(f"Backend error ({response.status_code}): {response.text}")
        st.stop()

    result = response.json()
    ddr = result.get("ddr_content", {})
    docx_filename = result.get("docx_filename", "")

    # ─────────────────────────────────────────────
    # SUCCESS HEADER + DOWNLOAD
    # ─────────────────────────────────────────────
    st.success("✅ DDR Report generated successfully!")

    # Fetch the docx for download
    docx_resp = requests.get(f"{BACKEND_URL}/download-report/{docx_filename}", timeout=60)
    if docx_resp.status_code == 200:
        st.download_button(
            label="⬇️ Download DDR Report (.docx)",
            data=docx_resp.content,
            file_name=docx_filename,
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
        )
    else:
        st.warning("DOCX download link unavailable. Try the /generate-report endpoint directly.")

    st.divider()

    # ─────────────────────────────────────────────
    # METRICS ROW
    # ─────────────────────────────────────────────
    areas = ddr.get("area_wise_observations", [])
    high_count = sum(1 for a in areas if str(a.get("severity", "")).lower() == "high")
    medium_count = sum(1 for a in areas if str(a.get("severity", "")).lower() == "medium")
    low_count = sum(1 for a in areas if str(a.get("severity", "")).lower() == "low")

    st.markdown("### 📊 Report At a Glance")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Areas Assessed", len(areas))
    m2.metric("🔴 High Severity", high_count)
    m3.metric("🟠 Medium Severity", medium_count)
    m4.metric("🟢 Low Severity", low_count)

    st.divider()

    # ─────────────────────────────────────────────
    # SECTION 1: Property Summary
    # ─────────────────────────────────────────────
    st.markdown("### 1️⃣ Property Issue Summary")
    st.markdown(
        f'<div class="section-card"><p style="margin:0;line-height:1.7;">{ddr.get("property_issue_summary", "Not Available")}</p></div>',
        unsafe_allow_html=True,
    )

    # ─────────────────────────────────────────────
    # SECTION 2–5: Area-wise table + detail expanders
    # ─────────────────────────────────────────────
    st.markdown("### 2️⃣ Area-wise Observations")

    if not areas:
        st.info("No area-wise observations extracted.")
    else:
        # Summary table
        table_rows = []
        for a in areas:
            sev = a.get("severity", "N/A")
            badge_class = {
                "high": "badge-high",
                "medium": "badge-medium",
                "low": "badge-low",
            }.get(str(sev).lower(), "")
            badge = f'<span class="{badge_class}">{sev}</span>' if badge_class else sev
            table_rows.append({
                "Area": a.get("area", "—"),
                "Severity": badge,
                "Conflict": "⚠️ Yes" if a.get("conflict") else "—",
            })

        # Render as HTML table
        header = "| Area | Severity | Conflict |"
        sep    = "|------|----------|---------|"
        rows   = [f"| {r['Area']} | {r['Severity']} | {r['Conflict']} |" for r in table_rows]
        # Use st.markdown for HTML-in-table trick via dataframe instead
        import pandas as pd
        df = pd.DataFrame([{
            "Area": a.get("area", "—"),
            "Severity": a.get("severity", "N/A"),
            "Has Conflict": "Yes" if a.get("conflict") else "No",
        } for a in areas])
        st.dataframe(df, use_container_width=True, hide_index=True)

        st.markdown("")

        # Detail expanders per area
        for idx, area_entry in enumerate(areas, 1):
            area_name = area_entry.get("area", "Unknown Area")
            sev = area_entry.get("severity", "N/A")
            sev_color = {"High": "🔴", "Medium": "🟠", "Low": "🟢"}.get(sev, "⚪")

            with st.expander(f"{sev_color} **{area_name}** — {sev} Severity", expanded=(idx == 1)):

                # Observation
                st.markdown('<div class="section-title">📋 Observation</div>', unsafe_allow_html=True)
                st.write(area_entry.get("combined_observation", "Not Available"))

                # Conflict
                conflict = area_entry.get("conflict")
                if conflict:
                    st.markdown(
                        f'<div class="conflict-box">⚠️ <strong>Conflict:</strong> {conflict}</div>',
                        unsafe_allow_html=True,
                    )

                col_a, col_b = st.columns(2)
                with col_a:
                    st.markdown('<div class="section-title">🔍 Probable Root Cause</div>', unsafe_allow_html=True)
                    st.write(area_entry.get("probable_root_cause", "Not Available"))

                    st.markdown('<div class="section-title">⚖️ Severity Reasoning</div>', unsafe_allow_html=True)
                    st.write(area_entry.get("severity_reasoning", "Not Available"))

                with col_b:
                    st.markdown('<div class="section-title">✅ Recommended Actions</div>', unsafe_allow_html=True)
                    st.write(area_entry.get("recommended_actions", "Not Available"))

                    page_refs = area_entry.get("page_references", {})
                    if page_refs:
                        st.markdown('<div class="section-title">📄 Page References</div>', unsafe_allow_html=True)
                        ref_parts = []
                        if page_refs.get("inspection"):
                            ref_parts.append(f"Inspection: p.{', '.join(str(p) for p in page_refs['inspection'])}")
                        if page_refs.get("thermal"):
                            ref_parts.append(f"Thermal: p.{', '.join(str(p) for p in page_refs['thermal'])}")
                        st.caption(" · ".join(ref_parts))

    st.divider()

    # ─────────────────────────────────────────────
    # SECTIONS 6 & 7
    # ─────────────────────────────────────────────
    col6, col7 = st.columns(2, gap="large")

    with col6:
        st.markdown("### 6️⃣ Additional Notes")
        st.markdown(
            f'<div class="section-card"><p style="margin:0;line-height:1.7;">{ddr.get("additional_notes", "Not Available")}</p></div>',
            unsafe_allow_html=True,
        )

    with col7:
        st.markdown("### 7️⃣ Missing or Unclear Information")
        st.markdown(
            f'<div class="section-card"><p style="margin:0;line-height:1.7;">{ddr.get("missing_or_unclear_information", "Not Available")}</p></div>',
            unsafe_allow_html=True,
        )

    st.divider()
    st.markdown(
        "<p style='text-align:center; color:#546e7a; font-size:0.82rem;'>"
        "Powered by Groq (Llama 3.3 70B) · LangChain · PyMuPDF · Tesseract OCR — 100% free stack"
        "</p>",
        unsafe_allow_html=True,
    )

else:
    # ─────────────────────────────────────────────
    # Idle state — show pipeline diagram
    # ─────────────────────────────────────────────
    st.markdown("### 🔄 How It Works")

    col_a, col_b, col_c, col_d = st.columns(4, gap="small")
    with col_a:
        st.markdown("""
        <div class="section-card" style="text-align:center;">
            <div style="font-size:2rem;">📄</div>
            <div style="font-weight:600;margin:0.4rem 0;">Extract</div>
            <div style="font-size:0.8rem;color:#78909c;">PyMuPDF extracts text + images page by page. OCR fallback for scanned pages.</div>
        </div>
        """, unsafe_allow_html=True)
    with col_b:
        st.markdown("""
        <div class="section-card" style="text-align:center;">
            <div style="font-size:2rem;">🤖</div>
            <div style="font-weight:600;margin:0.4rem 0;">Structure</div>
            <div style="font-size:0.8rem;color:#78909c;">Llama 3.3 70B reads both documents and extracts structured JSON observations.</div>
        </div>
        """, unsafe_allow_html=True)
    with col_c:
        st.markdown("""
        <div class="section-card" style="text-align:center;">
            <div style="font-size:2rem;">🔀</div>
            <div style="font-weight:600;margin:0.4rem 0;">Merge & Analyse</div>
            <div style="font-size:0.8rem;color:#78909c;">Deduplicates, flags conflicts, assigns severity, infers root causes.</div>
        </div>
        """, unsafe_allow_html=True)
    with col_d:
        st.markdown("""
        <div class="section-card" style="text-align:center;">
            <div style="font-size:2rem;">📋</div>
            <div style="font-weight:600;margin:0.4rem 0;">Report</div>
            <div style="font-size:0.8rem;color:#78909c;">Builds client-ready DOCX with all 7 DDR sections + images placed in context.</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("")
    st.info(
        "💡 **Tip:** The system generalises to any building inspection + thermal report PDFs — "
        "not just the sample files. Upload any similar documents.",
        icon="💡"
    )

    st.markdown(
        "<p style='text-align:center; color:#546e7a; font-size:0.82rem; margin-top: 2rem;'>"
        "Powered by Groq (Llama 3.3 70B) · LangChain · PyMuPDF · Tesseract OCR — 100% free stack"
        "</p>",
        unsafe_allow_html=True,
    )
