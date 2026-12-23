"""FormReady AI — Streamlit client for the existing local FastAPI server.

The UI does not contain an inference model or API credentials. Run FastAPI
separately on 127.0.0.1:8000. Enable file uploads explicitly for trusted testers
with FORMREADY_ALLOW_UPLOADS=1. Use fictional documents only.
"""
from __future__ import annotations

import json
import math
import os
import threading
import time
from pathlib import Path
from urllib.parse import quote

import requests
import streamlit as st


API = "http://127.0.0.1:8000"
MAX_DOCUMENTS = 5
MAX_TEXT = 1500
MAX_FILE_BYTES = 5 * 1024 * 1024
ALLOW_UPLOADS = os.environ.get("FORMREADY_ALLOW_UPLOADS") == "1"
DEMO_CASES = {
    "Missing document + different name": (False, False),
    "All documents + different name": (True, False),
    "All documents + matching names": (True, True),
}


class APIError(Exception):
    pass


@st.cache_resource
def backend_lock():
    # One expensive request at a time across Streamlit sessions.
    return threading.Lock()


def api(method, path, *, params=None, json_body=None, files=None,
        timeout=60, expensive=False):
    lock = backend_lock() if expensive else None
    if lock is not None and not lock.acquire(blocking=False):
        raise APIError("The server is processing another request. Please try again shortly.")
    try:
        with requests.Session() as session:
            session.trust_env = False
            response = session.request(
                method, API + path, params=params, json=json_body, files=files,
                timeout=(5, timeout), allow_redirects=False,
            )
        if not response.ok or 300 <= response.status_code < 400:
            # Do not forward internal stack traces, server environment or user text.
            body = response.text.lower()
            if "zerogpu" in body or "quota" in body or "runs limit" in body:
                raise APIError(
                    "The backend still depends on ZeroGPU or has exhausted its quota. "
                    "The host must configure local inference."
                )
            if response.status_code == 422:
                raise APIError("The API rejected the input. Check the document and name limits.")
            if response.status_code == 404:
                raise APIError("The requested internship or API endpoint was not found.")
            if path == "/documents/extract" and response.status_code == 400:
                raise APIError("Could not extract the file. Use a readable fictional PDF, TXT, PNG or JPG.")
            raise APIError(f"The backend returned HTTP {response.status_code}. Ask the host to check its terminal.")
        try:
            data = response.json()
        except ValueError as exc:
            raise APIError("The backend did not return JSON. Ask the host to check its terminal.") from exc
        if not isinstance(data, dict):
            raise APIError("Unexpected API response format.")
        return data
    except requests.Timeout as exc:
        raise APIError("The backend timed out. The host should check model generation.") from exc
    except requests.ConnectionError as exc:
        raise APIError("Local FastAPI is not reachable. The host must start it on port 8000.") from exc
    except requests.RequestException as exc:
        raise APIError("The request could not reach the backend.") from exc
    finally:
        if lock is not None:
            lock.release()


@st.cache_data(ttl=8, show_spinner=False)
def check_health():
    try:
        api("GET", "/health", timeout=5)
        return True
    except APIError:
        return False


def fetch_results(query):
    data = api("GET", "/internships/search", params={"q": query},
               timeout=120, expensive=True)
    results = data.get("results")
    if not isinstance(results, list):
        raise APIError("The backend returned an unexpected search result.")
    return [r for r in results if isinstance(r, dict)
            and isinstance(r.get("id"), str) and isinstance(r.get("title"), str)]


def fetch_internship(internship_id):
    data = api("GET", "/internships/" + quote(internship_id, safe=""))
    if not isinstance(data.get("id"), str) or not isinstance(data.get("required_documents"), list):
        raise APIError("The backend returned unexpected internship details.")
    return data


def validate_report_response(data):
    report = data.get("report")
    if not isinstance(report, dict):
        raise APIError("The model did not return a valid application report.")
    for field in ("missing_documents", "inconsistencies", "extracted_documents"):
        if not isinstance(report.get(field), list):
            raise APIError("The application report is missing a required list.")
    for field in ("is_complete", "is_consistent", "ready_to_apply"):
        if type(report.get(field)) is not bool:
            raise APIError("The application report is missing a valid status.")
    if any(not isinstance(x, str) for x in report["missing_documents"]):
        raise APIError("Invalid missing-document report.")
    if any(not isinstance(x, dict) for x in report["inconsistencies"] + report["extracted_documents"]):
        raise APIError("Invalid extracted-document report.")
    score = data.get("document_completion_score")
    if score is not None and (
        type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 100
    ):
        raise APIError("The model returned an invalid document completion score.")
    return data


def invalidate():
    st.session_state["analysis"] = None
    st.session_state["confirmed"] = False


def add_document(filename, text="", **metadata):
    next_id = st.session_state.next_id
    document_id = f"DOC{next_id:03d}"
    st.session_state.next_id += 1
    st.session_state.docs.append({
        "document_id": document_id,
        "filename": filename,
        "text": text[:MAX_TEXT],
        "truncated": bool(metadata.get("truncated", False) or len(text) > MAX_TEXT),
        "ocr_used": bool(metadata.get("ocr_used", False)),
        "pages_without_text": metadata.get("pages_without_text") or [],
    })
    st.session_state[f"text_{document_id}"] = text[:MAX_TEXT]
    invalidate()


def remove_document(document_id):
    st.session_state.docs = [d for d in st.session_state.docs if d["document_id"] != document_id]
    invalidate()


def update_text(document_id):
    for doc in st.session_state.docs:
        if doc["document_id"] == document_id:
            doc["text"] = st.session_state[f"text_{document_id}"]
            break
    invalidate()


def reset_documents():
    st.session_state.docs = []
    st.session_state.upload_version += 1
    invalidate()


def load_demo(case):
    # Retrieve real requirements from the existing API, not fabricated results.
    details = fetch_internship("INT001")
    results = fetch_results("AI Engineering Internship")
    reset_documents()
    st.session_state.selected = details
    st.session_state.results = results
    st.session_state.query = "AI Engineering Internship"
    st.session_state.applicant_name = "Test Applicant"
    complete, matching = DEMO_CASES[case]
    transcript_name = "Test Applicant" if matching else "Different Applicant"
    add_document("sample_cv.txt",
                 "Document: CV\nFull Name: Test Applicant\nSkills: Python, Machine Learning")
    add_document("sample_transcript.txt",
                 f"Document: Academic Transcript\nFull Name: {transcript_name}")
    if complete:
        add_document("sample_enrollment.txt",
                     "Document: Enrollment Certificate\nFull Name: Test Applicant\n"
                     "University: Demo University\nEnrollment Status: Active")


def payload_for_analysis():
    return {
        "internship_id": st.session_state.selected["id"],
        "applicant_name": st.session_state.applicant_name.strip(),
        "submitted_documents": [
            {"document_id": d["document_id"], "text": d["text"].strip()}
            for d in st.session_state.docs
        ],
    }


def render_report(data):
    if data is None:
        st.info("Select an internship, review your fictional documents, and run the analysis.")
        return
    report = data["report"]
    score = data.get("document_completion_score")
    c1, c2 = st.columns([1, 1])
    with c1:
        st.metric("Document completion", f"{score:g}%" if score is not None else "Not available")
        if score is not None:
            st.progress(float(score) / 100)
        st.caption("Required documents found, not admission likelihood.")
    with c2:
        if report["ready_to_apply"]:
            st.success("Checks complete")
            st.caption("No missing documents or name differences detected.")
        else:
            st.warning("Review needed")
            st.caption("Resolve the issues before applying.")
    left, right = st.columns(2)
    with left:
        st.markdown("**Missing documents**")
        if report["missing_documents"]:
            for item in report["missing_documents"]:
                st.text("• " + item)
        else:
            st.success("None detected")
    with right:
        st.markdown("**Name differences**")
        if report["inconsistencies"]:
            for item in report["inconsistencies"]:
                with st.container(border=True):
                    st.text(str(item.get("document_id", "")))
                    st.text("Expected: " + str(item.get("expected", "")))
                    st.text("Found: " + str(item.get("found", "")))
        else:
            st.success("None detected")
    st.markdown("**Extracted documents**")
    if report["extracted_documents"]:
        st.dataframe([
            {"ID": item.get("document_id", ""),
             "Type": item.get("document_type", ""),
             "Extracted name": item.get("extracted_name") or "Not found"}
            for item in report["extracted_documents"]
        ], hide_index=True, use_container_width=True)
    else:
        st.caption("The model did not return extracted documents.")
    st.download_button("Export JSON", json.dumps(data, ensure_ascii=False, indent=2),
                       file_name="formready-application-report.json", mime="application/json")
    with st.expander("View raw report"):
        st.json(data)
    st.caption("AI results require review. This tool does not verify authenticity, eligibility or acceptance.")


def main():
    st.set_page_config(page_title="FormReady AI", page_icon="📋", layout="wide")
    # Keep UI styling to static CSS; user or model content is never injected as HTML.
    st.markdown("""
    <style>
      .stApp {background-color: #f4f7f7; color: #14252d;}
      .block-container {max-width: 1280px; padding-top: 2rem; padding-bottom: 2.5rem;}
      div[data-testid="stVerticalBlockBorderWrapper"] {border-radius: 15px;}
      div[data-testid="stMetricValue"] {color: #087c75;}
      h1, h2, h3 {letter-spacing: -0.025em;}
      .formready-brand {font-size: 1.15rem; font-weight: 750; color: #087c75;}
    </style>
    """, unsafe_allow_html=True)

    defaults = {
        "query": "AI Engineering Internship", "results": [], "selected": None,
        "applicant_name": "", "docs": [], "next_id": 1, "upload_version": 0,
        "confirmed": False, "analysis": None, "last_analysis": 0.0,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    title, status = st.columns([4, 1])
    with title:
        st.markdown('<div class="formready-brand">FormReady AI</div>', unsafe_allow_html=True)
        st.title("Be ready before you apply.")
        st.write("Find an opportunity, review your documents, and check what is missing before submission.")
    with status:
        if check_health():
            st.success("Local API connected")
        else:
            st.error("Local API offline")
        if st.button("Refresh connection", use_container_width=True):
            check_health.clear()
            st.rerun()

    st.warning("Demo workspace. Opportunities are synthetic. Use fictional names and documents only. "
               "Your inputs are sent to the host computer for processing. Do not enter personal information.")

    with st.container(border=True):
        demo, action = st.columns([3, 1])
        with demo:
            demo_case = st.selectbox("Demo scenario", list(DEMO_CASES))
        with action:
            st.write("")
            if st.button("Load demo application", use_container_width=True):
                try:
                    with st.spinner("Loading internship requirements…"):
                        load_demo(demo_case)
                except APIError as exc:
                    st.error(str(exc))
        st.caption("Each demo loads inputs only. Click Analyze application to run the actual backend.")

    left, right = st.columns([1, 1.7])
    with left:
        with st.container(border=True):
            st.subheader("Find an opportunity")
            st.caption("Search the requirements database in English or Arabic.")
            with st.form("search_form"):
                query = st.text_input("Search internships", key="query", max_chars=200)
                search = st.form_submit_button("Search", use_container_width=True, type="primary")
            if search:
                if len(query.strip()) < 2:
                    st.warning("Enter at least two characters.")
                else:
                    try:
                        with st.spinner("Searching…"):
                            st.session_state.results = fetch_results(query.strip())
                    except APIError as exc:
                        st.error(str(exc))
            for result in st.session_state.results:
                if st.button(result["title"], key=f"select_{result['id']}", use_container_width=True):
                    try:
                        st.session_state.selected = fetch_internship(result["id"])
                        invalidate()
                    except APIError as exc:
                        st.error(str(exc))
            if not st.session_state.results:
                st.caption("Search for an internship or load a demo.")

        with st.container(border=True):
            st.subheader("Requirements")
            selected = st.session_state.selected
            if selected:
                st.text(str(selected.get("title", "")))
                st.caption(str(selected.get("category", "")))
                for required in selected["required_documents"]:
                    st.text("• " + str(required))
                skills = selected.get("requirements") or []
                if skills:
                    st.markdown("**Skills & eligibility**")
                    for skill in skills:
                        st.text("• " + str(skill))
                st.caption("Synthetic requirements for demonstration; not an official posting.")
            else:
                st.caption("Select an opportunity to see the requirements.")

    with right:
        with st.container(border=True):
            st.subheader("Prepare your documents")
            st.caption(f"{len(st.session_state.docs)} / {MAX_DOCUMENTS} documents")
            st.text_input("Applicant name (fictional)", key="applicant_name",
                          placeholder="Test Applicant", max_chars=120, on_change=invalidate)

            # Direct text input is sufficient for a public demonstration.
            a, b = st.columns(2)
            with a:
                if st.button("Add text document", disabled=len(st.session_state.docs) >= MAX_DOCUMENTS,
                             use_container_width=True):
                    add_document("fictional_document.txt")
                    st.rerun()
            with b:
                st.button("Clear documents", on_click=reset_documents,
                          disabled=not st.session_state.docs, use_container_width=True)

            if ALLOW_UPLOADS:
                upload_consent = st.checkbox("I will upload fictional files only (no personal data).",
                                             key="upload_consent")
                if upload_consent:
                    files = st.file_uploader(
                        "Choose fictional documents (max. 5 MB each)",
                        type=["pdf", "txt", "png", "jpg", "jpeg"], accept_multiple_files=True,
                        disabled=len(st.session_state.docs) >= MAX_DOCUMENTS,
                        key=f"upload_{st.session_state.upload_version}",
                    )
                    if st.button("Extract text", disabled=not files):
                        if len(files) + len(st.session_state.docs) > MAX_DOCUMENTS:
                            st.error("You can review at most five documents.")
                        elif any(f.size < 1 or f.size > MAX_FILE_BYTES for f in files):
                            st.error("Each file must be nonempty and 5 MB or smaller.")
                        else:
                            errors = []
                            added = 0
                            with st.spinner("Extracting text…"):
                                for f in files:
                                    filename = Path(f.name.replace("\\", "/")).name[:240]
                                    try:
                                        data = api("POST", "/documents/extract", expensive=True, timeout=180,
                                                   files={"file": (filename, f.getvalue(), f.type or "application/octet-stream")})
                                        raw_text = data.get("text")
                                        if not isinstance(raw_text, str) or not raw_text.strip():
                                            raise APIError("No readable text was returned.")
                                        add_document(filename, raw_text, truncated=data.get("truncated"),
                                                     ocr_used=data.get("ocr_used"),
                                                     pages_without_text=data.get("pages_without_text"))
                                        added += 1
                                    except APIError as exc:
                                        errors.append(str(exc))
                            # Clear the uploader on the next run, including partial failures.
                            st.session_state.upload_version += 1
                            st.session_state.upload_feedback = (added, errors)
                            st.rerun()
                    feedback = st.session_state.pop("upload_feedback", None)
                    if feedback:
                        added, errors = feedback
                        if added:
                            st.success(f"Extracted {added} document(s). Review the text below.")
                        for error in errors:
                            st.error(error)
            else:
                st.caption("Demo mode: use the sample cases or add fictional text. File uploads are disabled.")

            for doc in st.session_state.docs:
                document_id = doc["document_id"]
                with st.container(border=True):
                    heading, delete = st.columns([4, 1])
                    with heading:
                        st.text(f"{document_id} — {doc['filename']}")
                        if doc["ocr_used"]:
                            st.caption("OCR used")
                    with delete:
                        st.button("Remove", key=f"remove_{document_id}",
                                  on_click=remove_document, args=(document_id,))
                    if doc["truncated"] or doc["pages_without_text"]:
                        st.warning("Extraction may be incomplete. Review and edit the text.")
                    st.text_area("Review extracted text", key=f"text_{document_id}",
                                 max_chars=MAX_TEXT, height=120, on_change=update_text,
                                 args=(document_id,))
                    st.caption(f"{len(doc['text'])} / {MAX_TEXT} characters")

            confirmed = st.checkbox("I reviewed the text and confirm all inputs are fictional.",
                                    key="confirmed", disabled=not st.session_state.docs)
            can_analyze = bool(
                st.session_state.selected
                and st.session_state.applicant_name.strip()
                and st.session_state.docs
                and all(d["text"].strip() for d in st.session_state.docs)
                and confirmed
            )
            if st.button("Analyze application", type="primary", use_container_width=True,
                         disabled=not can_analyze):
                if time.monotonic() - st.session_state.last_analysis < 10:
                    st.warning("Please wait a few seconds before running another analysis.")
                else:
                    st.session_state.last_analysis = time.monotonic()
                    st.session_state.analysis = None
                    try:
                        with st.spinner("Analyzing application with the backend model…"):
                            result = api("POST", "/analyze", json_body=payload_for_analysis(),
                                         timeout=300, expensive=True)
                            st.session_state.analysis = validate_report_response(result)
                    except APIError as exc:
                        st.error(str(exc))

        with st.container(border=True):
            st.subheader("Application report")
            render_report(st.session_state.analysis)

    with st.expander("Model evaluation — earlier Kaggle experiment"):
        st.caption("Historical results on 30 held-out synthetic test samples; not a live benchmark.")
        st.table([
            {"Metric": "Strict JSON validity", "Base": "0%", "Fine-tuned": "100%"},
            {"Metric": "Schema validity after normalization", "Base": "93.33%", "Fine-tuned": "100%"},
            {"Metric": "Missing document accuracy", "Base": "46.67%", "Fine-tuned": "100%"},
            {"Metric": "Readiness accuracy", "Base": "83.33%", "Fine-tuned": "100%"},
            {"Metric": "Name inconsistency accuracy", "Base": "56.67%", "Fine-tuned": "100%"},
            {"Metric": "Document extraction F1", "Base": "70.83%", "Fine-tuned": "100%"},
            {"Metric": "Average generation time", "Base": "10.29s", "Fine-tuned": "14.94s"},
        ])
        st.caption("Timing was measured on Kaggle, not on this server. These results do not establish real-world accuracy.")
    st.caption("FormReady AI · Internship project · Fictional demo only")


if __name__ == "__main__":
    main()
