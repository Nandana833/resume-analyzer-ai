import os
import tempfile
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from extractor import extract_text
from analyzer import analyze_resume

app = FastAPI(title="Resume Analyzer API")

# lets your React app (running on a different port) call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

MAX_SIZE = 5 * 1024 * 1024  # 5 MB


@app.get("/")
def health():
    return {"status": "ok"}


@app.post("/analyze")
def analyze(resume: UploadFile = File(...), job_description: str = Form(...)):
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

    return analyze_resume(resume_text, job_description)