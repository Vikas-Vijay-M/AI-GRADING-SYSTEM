from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
import os
import uuid
import shutil
import tempfile

from docling.document_converter import DocumentConverter

app = FastAPI()

@app.post("/upload-pdf-docling/")
async def process_pdf(file: UploadFile = File(...)):
    try:
        # Create unique temp directory
        base_temp_dir = tempfile.gettempdir()
        job_id = str(uuid.uuid4())
        job_dir = os.path.join(base_temp_dir, job_id)

        os.makedirs(job_dir, exist_ok=True)

        # Subfolders
        tables_dir = os.path.join(job_dir, "tables")
        images_dir = os.path.join(job_dir, "images")

        os.makedirs(tables_dir, exist_ok=True)
        os.makedirs(images_dir, exist_ok=True)

        # Save uploaded PDF
        pdf_path = os.path.join(job_dir, "original.pdf")
        with open(pdf_path, "wb") as f:
            f.write(await file.read())

        # 🔹 DOCILING CONVERSION
        converter = DocumentConverter(enable_ocr=False)
        result = converter.convert(pdf_path)

        # 🔹 Save Markdown
        markdown_path = os.path.join(job_dir, "output.md")
        with open(markdown_path, "w", encoding="utf-8") as f:
            f.write(result.document.export_to_markdown())

        # 🔹 Extract Tables
        tables = result.document.tables
        table_files = []

        for i, table in enumerate(tables):
            table_path = os.path.join(tables_dir, f"table_{i}.md")
            with open(table_path, "w", encoding="utf-8") as f:
                f.write(table.export_to_markdown())
            table_files.append(table_path)

        # 🔹 Extract Images
        image_files = []
        for i, image in enumerate(result.document.images):
            image_path = os.path.join(images_dir, f"image_{i}.png")
            image.save(image_path)
            image_files.append(image_path)

        return JSONResponse({
            "job_id": job_id,
            "markdown_file": markdown_path,
            "tables_extracted": len(table_files),
            "images_extracted": len(image_files),
            "tables": table_files,
            "images": image_files
        })

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})