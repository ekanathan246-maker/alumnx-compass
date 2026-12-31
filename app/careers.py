import io
import re
import zipfile

from docx import Document
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from pypdf import PdfReader

from .matching import clean, skills
from .matching import rank as rank
from .portal import search as search


class Profile(BaseModel):
    years_experience: float | None = Field(None, ge=0, le=80)
    model_config = ConfigDict(extra="forbid")
    skills: list[str] = Field(default_factory=list, max_length=80)
    experience: list[str] = Field(default_factory=list, max_length=20)
    projects: list[str] = Field(default_factory=list, max_length=20)
    education: list[str] = Field(default_factory=list, max_length=20)


def parse(name, data):
    try:
        if name.lower().endswith(".pdf") and data.startswith(b"%PDF"):
            pdf = PdfReader(io.BytesIO(data))
            if len(pdf.pages) > 15:
                raise ValueError()
            body = "\n".join(p.extract_text() for p in pdf.pages)
        elif name.lower().endswith(".docx"):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if sum(x.file_size for x in z.infolist()) > 20000000:
                    raise ValueError()
            doc = Document(io.BytesIO(data))
            body = "\n".join(
                [p.text for p in doc.paragraphs]
                + [
                    cell.text
                    for t in doc.tables
                    for row in t.rows
                    for cell in row.cells
                ]
            )
        else:
            raise ValueError()
        if not body.strip():
            raise ValueError()
    except Exception:
        raise HTTPException(422, "Use a readable PDF or DOCX of up to 15 PDF pages")
    if len(body) > 100000:
        raise HTTPException(422, "Resume text too long")
    result = Profile(skills=skills(body))
    section = None
    for raw in body.splitlines():
        line = clean(raw[:500]).strip(" •-")
        if not line:
            continue
        heading = line.lower().strip(": ")
        if heading in (
            "skills",
            "technical skills",
            "summary",
            "certifications",
            "languages",
            "interests",
            "contact",
        ):
            section = None
            continue
        if heading in (
            "experience",
            "work experience",
            "professional experience",
            "employment",
            "internships",
        ):
            section = "experience"
            continue
        if heading in ("education", "qualifications", "academic background"):
            section = "education"
            continue
        if heading in (
            "projects",
            "personal projects",
            "academic projects",
            "selected projects",
        ):
            section = "projects"
            continue
        key = section
        if not key:
            for k, pat in [
                ("education", r"degree|b[.]?tech|bachelor|master|university|college"),
                ("projects", "project|built|developed"),
                ("experience", "intern|years?|engineer|developer"),
            ]:
                if re.search(pat, line, re.I):
                    key = k
                    break
        if key:
            group = getattr(result, key)
            if len(group) < 20 and line[:240] not in group:
                group.append(line[:240])
    return result
