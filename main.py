from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
import os, uuid, gc, certifi

from PyPDF2 import PdfReader, PdfWriter
from docling.document_converter import DocumentConverter

os.environ['SSL_CERT_FILE'] = certifi.where()

app = FastAPI()

BASE_DIR = os.path.join(os.getcwd(), "temp")
os.makedirs(BASE_DIR, exist_ok=True)

CHUNK_SIZE = 3   # 🔥 VERY IMPORTANT


# -------------------------------
# Split PDF
# -------------------------------
def split_pdf(pdf_path, output_dir, chunk_size):
    reader = PdfReader(pdf_path)
    total = len(reader.pages)

    paths = []

    for i in range(0, total, chunk_size):
        writer = PdfWriter()

        for j in range(i, min(i + chunk_size, total)):
            writer.add_page(reader.pages[j])

        path = os.path.join(output_dir, f"chunk_{i}.pdf")

        with open(path, "wb") as f:
            writer.write(f)

        paths.append(path)

    return paths


# -------------------------------
# Process chunk safely
# -------------------------------
def process_chunk(chunk_path):
    try:
        converter = DocumentConverter()

        result = converter.convert(chunk_path)
        md = result.document.export_to_markdown()

        # 🔥 FREE MEMORY
        del converter
        del result
        gc.collect()

        return md

    except Exception as e:
        print(f"FAILED chunk: {chunk_path} -> {e}")
        return ""


# -------------------------------
# API
# -------------------------------
@app.post("/process-pdf/")
async def process_pdf(file: UploadFile = File(...)):
    try:
        job_id = str(uuid.uuid4())
        job_dir = os.path.join(BASE_DIR, job_id)
        os.makedirs(job_dir, exist_ok=True)

        pdf_path = os.path.join(job_dir, "input.pdf")
        with open(pdf_path, "wb") as f:
            f.write(await file.read())

        chunks = split_pdf(pdf_path, job_dir, CHUNK_SIZE)

        final_md = ""

        for chunk in chunks:
            print(f"Processing: {chunk}")

            md = process_chunk(chunk)

            if md:
                final_md += md + "\n\n"

        final_path = os.path.join(job_dir, "final.md")

        with open(final_path, "w", encoding="utf-8") as f:
            f.write(final_md)

        return {
            "job_id": job_id,
            "output": final_path,
            "chunks": len(chunks)
        }

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})