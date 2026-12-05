import os
import tempfile

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel

from analyzer import analyze_resume
from extractor import extract_text
from resume_builder import build_docx

app = FastAPI(title="Resume Analyzer API")

# lets your React app (running on a different port) call this API
ALLOWED_ORIGINS = os.environ.get(
    "ALLOWED_ORIGINS", "http://localhost:5173,http://localhost:3000"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_SIZE = 5 * 1024 * 1024  # 5 MB


class TextRequest(BaseModel):
    resume_text: str
    job_description: str
    job_title: str = ""
    filename: str = ""


class BuildRequest(BaseModel):
    resume_text: str


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze(
    resume: UploadFile = File(...),
    job_description: str = Form(...),
    job_title: str = Form(""),
):
    filename = (resume.filename or "").lower()
    if not filename.endswith((".pdf", ".docx")):
        raise HTTPException(status_code=400, detail="Please upload a PDF or DOCX file.")
    if len(job_description.split()) < 10:
        raise HTTPException(status_code=400, detail="The job description is too short.")

    content = resume.file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(status_code=413, detail="File is too large (max 5 MB).")

    # extractor.py reads from a file path, so save the upload temporarily
    suffix = os.path.splitext(filename)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        resume_text = extract_text(tmp_path)
    except Exception:
        raise HTTPException(status_code=422, detail="Could not read this file. It may be corrupted.")
    finally:
        os.remove(tmp_path)  # always delete the temp copy of the resume

    if len(resume_text.split()) < 30:
        raise HTTPException(
            status_code=422,
            detail="Could not extract text. Scanned or image-only PDFs are not supported.",
        )

    result = analyze_resume(resume_text, job_description,
                            job_title.strip()[:100], resume.filename)
    result["resume_text"] = resume_text   # so the frontend can show it in the editor
    return result


@app.post("/analyze-text")
def analyze_text(req: TextRequest):
    if len(req.resume_text.split()) < 30:
        raise HTTPException(status_code=400, detail="The resume text is too short.")
    if len(req.resume_text) > 60000:
        raise HTTPException(status_code=413, detail="The resume text is too long.")
    if len(req.job_description.split()) < 10:
        raise HTTPException(status_code=400, detail="The job description is too short.")
    return analyze_resume(req.resume_text, req.job_description,
                          req.job_title.strip()[:100], req.filename or None)


@app.post("/generate-resume")
def generate_resume(req: BuildRequest):
    if len(req.resume_text.split()) < 30:
        raise HTTPException(status_code=400, detail="The resume text is too short.")
    if len(req.resume_text) > 60000:
        raise HTTPException(status_code=413, detail="The resume text is too long.")
    data = build_docx(req.resume_text)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": 'attachment; filename="improved_resume.docx"'},
    )