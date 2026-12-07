"""Resume file validation, text extraction (PDF/DOCX), and structured parsing."""

import io
import os
import re
from typing import Dict, List, Optional, Tuple

import docx
import fitz  # PyMuPDF
from fastapi import HTTPException, UploadFile, status
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.profile import EducationItem, ExperienceItem, ProfileProjectInput
from app.schemas.resume import ExtractedResumeData, ResumeExtractionResponse
from app.services.ai_client import generate_json_with_ollama
from app.services.profile_service import normalize_skill_name

# Curated technical & domain skills vocabulary for deterministic extraction
KNOWN_SKILLS: Dict[str, str] = {
    "python": "Python",
    "c": "C",
    "c++": "C++",
    "java": "Java",
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "go": "Go",
    "rust": "Rust",
    "sql": "SQL",
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "react": "React",
    "next.js": "Next.js",
    "node.js": "Node.js",
    "express": "Express",
    "postgresql": "PostgreSQL",
    "mysql": "MySQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "supabase": "Supabase",
    "prisma": "Prisma",
    "sqlalchemy": "SQLAlchemy",
    "alembic": "Alembic",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "aws": "AWS",
    "gcp": "GCP",
    "azure": "Azure",
    "git": "Git",
    "linux": "Linux",
    "tailwind css": "Tailwind CSS",
    "html": "HTML",
    "css": "CSS",
    "graphql": "GraphQL",
    "rest": "REST APIs",
    "rest apis": "REST APIs",
    "jwt": "JWT",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "scikit-learn": "Scikit-learn",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "langchain": "LangChain",
    "playwright": "Playwright",
    "pytest": "Pytest",
}

SECTION_HEADERS: Dict[str, Tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "about", "objective", "profile"),
    "education": ("education", "academic background", "academics", "qualifications"),
    "skills": ("skills", "technical skills", "tech stack", "technologies", "core competencies"),
    "experience": ("experience", "work experience", "employment", "internships", "professional experience"),
    "projects": ("projects", "personal projects", "key projects", "academic projects"),
    "interests": ("interests", "areas of interest", "hobbies"),
}


def _extract_pdf_text(data: bytes) -> str:
    if not data.lstrip().startswith(b"%PDF-"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file header. Please upload a valid PDF document.",
        )
    try:
        doc = fitz.open(stream=data, filetype="pdf")
        pages = [page.get_text("text") for page in doc]
        doc.close()
        return "\n".join(pages).strip()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or unreadable PDF document.",
        ) from exc


def _extract_docx_text(data: bytes) -> str:
    if not data.startswith(b"PK\x03\x04"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid DOCX file signature. Please upload a valid DOCX document.",
        )
    try:
        document = docx.Document(io.BytesIO(data))
        parts: List[str] = [p.text for p in document.paragraphs if p.text.strip()]
        for table in document.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    parts.append(row_text)
        return "\n".join(parts).strip()
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Corrupted or unreadable DOCX document.",
        ) from exc


def _detect_section(line: str) -> Optional[str]:
    cleaned = re.sub(r"[:\-_|]+$", "", line.strip().lower()).strip()
    if len(cleaned) > 45:
        return None
    for section, aliases in SECTION_HEADERS.items():
        if cleaned in aliases:
            return section
    return None


def _extract_name(lines: List[str]) -> str:
    for line in lines[:6]:
        candidate = line.strip()
        if not candidate or "@" in candidate or "http" in candidate.lower():
            continue
        if _detect_section(candidate) is not None:
            continue
        if re.search(r"\d{5,}", candidate):
            continue
        words = candidate.split()
        if 1 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            return candidate
    return ""


def _dedupe_skills(raw_skills: List[str]) -> List[str]:
    seen = set()
    result: List[str] = []
    for raw in raw_skills:
        cleaned = " ".join(raw.strip(" •-*·\t").split())
        if not cleaned or len(cleaned) > 50:
            continue
        norm = normalize_skill_name(cleaned)
        if norm in seen:
            continue
        seen.add(norm)
        result.append(KNOWN_SKILLS.get(norm, cleaned))
    return result


def _scan_known_skills(text: str) -> List[str]:
    found: List[str] = []
    lower_text = text.lower()
    for key, display in KNOWN_SKILLS.items():
        if key in ("c", "c++"):
            if key == "c++" and re.search(r"(?<![a-z0-9])c\+\+(?![a-z0-9])", lower_text):
                found.append(display)
            elif key == "c" and re.search(r"(?<![a-z0-9+])c(?![a-z0-9+#])", lower_text):
                found.append(display)
        else:
            pattern = rf"(?<![a-z0-9]){re.escape(key)}(?![a-z0-9])"
            if re.search(pattern, lower_text):
                found.append(display)
    return found


def _parse_education(lines: List[str]) -> List[EducationItem]:
    items: List[EducationItem] = []
    for line in lines:
        cleaned = line.strip(" •-*·\t")
        if len(cleaned) < 4:
            continue
        year_match = re.search(r"\b(19\d{2}|20\d{2})(?:\s*[-–]\s*(?:19\d{2}|20\d{2}|present))?\b", cleaned, re.I)
        year = year_match.group(0) if year_match else ""
        parts = [p.strip() for p in re.split(r"\s*[|–—-]\s*|,\s*", cleaned) if p.strip()]
        if not parts:
            continue
        institution = parts[0]
        degree = parts[1] if len(parts) > 1 else ""
        if year and degree == year:
            degree = ""
        items.append(EducationItem(institution=institution[:200], degree=degree[:150], year=year[:40]))
    return items[:6]


def _parse_experience(lines: List[str]) -> List[ExperienceItem]:
    items: List[ExperienceItem] = []
    current: Optional[ExperienceItem] = None

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        is_bullet = stripped.startswith(("-", "•", "*"))
        cleaned = stripped.lstrip(" •-*·\t").strip()
        if not cleaned:
            continue

        if is_bullet and current is not None:
            current.highlights.append(cleaned)
            continue

        if any(sep in cleaned for sep in ("|", " at ", " - ", " — ")) and len(cleaned) < 160:
            parts = [p.strip() for p in re.split(r"\s*\|\s*|\s+at\s+|\s+[—-]\s+", cleaned, maxsplit=2) if p.strip()]
            role = parts[0] if parts else cleaned
            company = parts[1] if len(parts) > 1 else "Unspecified"
            duration = parts[2] if len(parts) > 2 else ""
            current = ExperienceItem(company=company[:200], role=role[:150], duration=duration[:80], highlights=[])
            items.append(current)
        elif current is not None:
            current.highlights.append(cleaned)
        else:
            current = ExperienceItem(company="Unspecified", role=cleaned[:150], duration="", highlights=[])
            items.append(current)

    return items[:10]


def _parse_projects(lines: List[str]) -> List[ProfileProjectInput]:
    projects: List[ProfileProjectInput] = []
    current: Optional[ProfileProjectInput] = None

    for raw in lines:
        stripped = raw.strip()
        if not stripped:
            continue
        is_bullet = stripped.startswith(("-", "•", "*"))
        cleaned = stripped.lstrip(" •-*·\t").strip()
        if not cleaned:
            continue

        if not is_bullet and (":" in cleaned or " - " in cleaned or " — " in cleaned or len(cleaned) < 80):
            if ":" in cleaned:
                title, desc = cleaned.split(":", 1)
            elif " — " in cleaned:
                title, desc = cleaned.split(" — ", 1)
            elif " - " in cleaned:
                title, desc = cleaned.split(" - ", 1)
            else:
                title, desc = cleaned, ""
            title = title.strip()[:200]
            desc = desc.strip()
            stack = _scan_known_skills(cleaned)
            current = ProfileProjectInput(title=title, description=desc, tech_stack=stack)
            projects.append(current)
        elif current is not None:
            current.description = f"{current.description} {cleaned}".strip()
            current.tech_stack = _dedupe_skills(current.tech_stack + _scan_known_skills(cleaned))
        else:
            current = ProfileProjectInput(
                title=cleaned[:200],
                description="",
                tech_stack=_scan_known_skills(cleaned),
            )
            projects.append(current)

    return projects[:10]


def _extract_deterministically(text: str) -> ExtractedResumeData:
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    sections: Dict[str, List[str]] = {k: [] for k in SECTION_HEADERS}
    active_section: Optional[str] = None

    for line in lines:
        detected = _detect_section(line)
        if detected:
            active_section = detected
            continue
        if ":" in line:
            prefix, rest = line.split(":", 1)
            inline_section = _detect_section(prefix)
            if inline_section and rest.strip():
                active_section = inline_section
                sections[active_section].append(rest.strip())
                continue
        if active_section:
            sections[active_section].append(line)

    raw_skill_tokens: List[str] = []
    for skill_line in sections["skills"]:
        cleaned_line = skill_line.split(":", 1)[-1] if ":" in skill_line else skill_line
        raw_skill_tokens.extend(re.split(r"[,;|/•]", cleaned_line))

    skills = _dedupe_skills(raw_skill_tokens + _scan_known_skills(text))

    interests: List[str] = []
    seen_interests = set()
    for item_line in sections["interests"]:
        for token in re.split(r"[,;|•]", item_line):
            cleaned = token.strip(" •-*·\t")
            if cleaned and cleaned.lower() not in seen_interests:
                seen_interests.add(cleaned.lower())
                interests.append(cleaned)

    summary = " ".join(s.strip() for s in sections["summary"]).strip()[:2000]

    return ExtractedResumeData(
        full_name=_extract_name(lines),
        headline="",
        summary=summary,
        education=_parse_education(sections["education"]),
        experience=_parse_experience(sections["experience"]),
        skills=skills,
        projects=_parse_projects(sections["projects"]),
        interests=interests[:15],
    )


def _extract_with_ollama(text: str) -> Optional[ExtractedResumeData]:
    system_prompt = (
        "You extract factual resume details into strict JSON. "
        "Never invent missing facts, companies, degrees, or projects. "
        "Return JSON keys: full_name (string), headline (string), summary (string), "
        "education (list of {institution, degree, year}), "
        "experience (list of {company, role, duration, highlights}), "
        "skills (list of strings), "
        "projects (list of {title, description, tech_stack, url}), "
        "interests (list of strings)."
    )
    prompt = f"Extract structured facts from this resume text:\n\n{text[:12000]}"
    raw = generate_json_with_ollama(prompt=prompt, system_prompt=system_prompt)
    if raw is None:
        return None
    try:
        parsed = ExtractedResumeData.model_validate(raw)
        parsed.skills = _dedupe_skills(parsed.skills)
        return parsed
    except ValidationError:
        return None


def _build_warnings(data: ExtractedResumeData) -> List[str]:
    warnings: List[str] = []
    if not data.full_name:
        warnings.append("Full name could not be reliably detected; please verify before saving.")
    if not data.education:
        warnings.append("Education section was not found or could not be parsed.")
    if not data.skills:
        warnings.append("No technical skills were detected; please add your skills manually.")
    if not data.experience:
        warnings.append("Work experience section was not found in the resume.")
    if not data.projects:
        warnings.append("Projects section was not found; adding projects improves startup match quality.")
    if not data.interests:
        warnings.append("Interests section was not found; add preferred domains manually if applicable.")
    return warnings


async def process_resume_upload(file: UploadFile) -> ResumeExtractionResponse:
    """Validate an uploaded PDF/DOCX resume and return unpersisted structured JSON for review."""
    settings = get_settings()
    filename = file.filename or "resume"
    ext = os.path.splitext(filename)[1].lower()
    if ext not in (".pdf", ".docx"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file format. Only .pdf and .docx resumes are supported.",
        )

    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )

    if len(raw_bytes) > settings.MAX_RESUME_SIZE_BYTES:
        max_mb = settings.MAX_RESUME_SIZE_BYTES // (1024 * 1024)
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Resume file exceeds the {max_mb} MB limit.",
        )

    text = _extract_pdf_text(raw_bytes) if ext == ".pdf" else _extract_docx_text(raw_bytes)
    if not text or len(text.strip()) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No readable text was found in the uploaded document.",
        )

    extraction_mode = "ollama"
    extracted = _extract_with_ollama(text)
    if extracted is None:
        extraction_mode = "deterministic_fallback"
        extracted = _extract_deterministically(text)

    warnings = _build_warnings(extracted)
    return ResumeExtractionResponse(
        extraction_mode=extraction_mode,
        filename=filename,
        character_count=len(text),
        warnings=warnings,
        extracted=extracted,
    )
