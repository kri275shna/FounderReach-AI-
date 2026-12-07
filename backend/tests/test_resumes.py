"""Tests for PDF/DOCX resume extraction, validation, edge cases, and review safety."""

import io
import docx
import fitz
from fastapi.testclient import TestClient

from tests.conftest import register_and_get_headers


def _make_sample_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text, fontsize=10)
    data = doc.tobytes()
    doc.close()
    return data


def _make_sample_docx(lines: list[str]) -> bytes:
    document = docx.Document()
    for line in lines:
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def test_extract_valid_pdf_does_not_auto_save_profile(client: TestClient) -> None:
    headers = register_and_get_headers(client)
    resume_text = """Krishna Sharma
Summary
Recent ECE graduate building backend APIs with Python and FastAPI.
Education
MANIT Bhopal | B.Tech ECE | 2025
Skills
Python, FastAPI, Postgres, PostgreSQL, Docker, SQL
Experience
Backend Intern at TechCo - 2024
- Built REST APIs with FastAPI and PostgreSQL
Projects
AstralyTiQ: No-code analytics platform using FastAPI and Supabase
Mini Lead CRM: Lead management backend in Python
Interests
Developer Tools, Fintech
"""
    pdf_bytes = _make_sample_pdf(resume_text)
    resp = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("krishna_resume.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["extraction_mode"] == "deterministic_fallback"
    extracted = data["extracted"]
    assert extracted["full_name"] == "Krishna Sharma"
    assert "Python" in extracted["skills"]
    assert "FastAPI" in extracted["skills"]
    assert extracted["skills"].count("PostgreSQL") == 1
    assert len(extracted["education"]) >= 1
    assert len(extracted["projects"]) >= 1
    assert "Developer Tools" in extracted["interests"]

    # Confirm extraction did NOT auto-save or approve the user's profile
    profile = client.get("/api/v1/profile", headers=headers).json()
    assert profile["is_approved"] is False
    assert profile["skills"] == []


def test_extract_valid_docx_and_missing_section_warnings(client: TestClient) -> None:
    headers = register_and_get_headers(client, email="docxuser@example.com")
    docx_bytes = _make_sample_docx(
        [
            "Diya Verma",
            "Skills",
            "React, TypeScript, Next.js, Tailwind CSS",
        ]
    )
    resp = client.post(
        "/api/v1/resumes/extract",
        files={
            "file": (
                "diya_cv.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers=headers,
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert data["extracted"]["full_name"] == "Diya Verma"
    assert "React" in data["extracted"]["skills"]
    assert "TypeScript" in data["extracted"]["skills"]
    # Missing sections must remain empty and emit warnings (never fabricated)
    assert data["extracted"]["education"] == []
    assert data["extracted"]["projects"] == []
    assert any("Education" in w for w in data["warnings"])


def test_reject_empty_unsupported_corrupted_and_large_files(client: TestClient) -> None:
    headers = register_and_get_headers(client, email="edge@example.com")

    # 1. Unsupported format
    txt_resp = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("resume.txt", b"Python developer", "text/plain")},
        headers=headers,
    )
    assert txt_resp.status_code == 400

    # 2. Empty file
    empty_resp = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("empty.pdf", b"", "application/pdf")},
        headers=headers,
    )
    assert empty_resp.status_code == 400

    # 3. Corrupted PDF (invalid header and invalid body)
    bad_hdr = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("fake.pdf", b"NOT_A_PDF_FILE", "application/pdf")},
        headers=headers,
    )
    assert bad_hdr.status_code == 400

    bad_pdf = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("corrupt.pdf", b"%PDF-1.4\ncorrupted_stream", "application/pdf")},
        headers=headers,
    )
    assert bad_pdf.status_code == 400

    # 4. Corrupted DOCX
    bad_docx = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("corrupt.docx", b"PK\x03\x04corrupted_zip", "application/octet-stream")},
        headers=headers,
    )
    assert bad_docx.status_code == 400

    # 5. Oversized file (> 5 MB)
    oversized = b"%PDF-1.4\n" + (b"0" * (5 * 1024 * 1024 + 100))
    big_resp = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("huge.pdf", oversized, "application/pdf")},
        headers=headers,
    )
    assert big_resp.status_code == 413


def test_ollama_failure_falls_back_gracefully(client: TestClient, monkeypatch) -> None:
    headers = register_and_get_headers(client, email="fallback@example.com")
    monkeypatch.setattr("app.services.resume_service.generate_json_with_ollama", lambda **kwargs: None)

    pdf_bytes = _make_sample_pdf("Rohan Mehta\nSkills\nPython, PostgreSQL")
    resp = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("rohan.pdf", pdf_bytes, "application/pdf")},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["extraction_mode"] == "deterministic_fallback"
    assert "Python" in resp.json()["extracted"]["skills"]


def test_resume_extract_requires_auth(client: TestClient) -> None:
    pdf_bytes = _make_sample_pdf("Unauthenticated User\nSkills\nPython")
    resp = client.post(
        "/api/v1/resumes/extract",
        files={"file": ("cv.pdf", pdf_bytes, "application/pdf")},
    )
    assert resp.status_code == 401
