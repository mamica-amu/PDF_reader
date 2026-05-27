from __future__ import annotations

import json
import shutil
import time
import uuid
import urllib.request
from pathlib import Path
from typing import Any

import fitz
from flask import Flask, jsonify, render_template, request, send_from_directory
from werkzeug.utils import secure_filename


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
MAX_DOWNLOAD_BYTES = 75 * 1024 * 1024

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_DOWNLOAD_BYTES


def ensure_dirs() -> None:
    UPLOAD_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)


def safe_pdf_name(name: str) -> str:
    filename = secure_filename(name or "document.pdf")
    if not filename.lower().endswith(".pdf"):
        filename += ".pdf"
    return filename


def download_pdf(url: str, target: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": "PDF-Layer-Extractor/1.0"})
    with urllib.request.urlopen(req, timeout=20) as response:
        content_type = response.headers.get("Content-Type", "")
        if "pdf" not in content_type.lower() and not url.lower().split("?")[0].endswith(".pdf"):
            raise ValueError("Podany URL nie wygląda jak plik PDF.")

        total = 0
        with target.open("wb") as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_DOWNLOAD_BYTES:
                    raise ValueError("Plik PDF przekracza limit 75 MB.")
                handle.write(chunk)


def extract_header(pages: list[dict[str, Any]]) -> str:
    if not pages:
        return ""

    lines: list[str] = []
    for block in pages[0]["blocks"]:
        top = block["bbox"][1]
        if top <= pages[0]["height"] * 0.25:
            text = " ".join(block["text"].split())
            if text:
                lines.append(text)
        if len(lines) >= 3:
            break

    if not lines:
        lines = [line.strip() for line in pages[0]["text"].splitlines() if line.strip()][:3]
    return "\n".join(lines)


def export_text(doc: fitz.Document, output_path: Path) -> list[dict[str, Any]]:
    pages: list[dict[str, Any]] = []
    for page_index, page in enumerate(doc, start=1):
        blocks = []
        for block in page.get_text("blocks"):
            x0, y0, x1, y1, text, block_no, block_type = block[:7]
            if block_type == 0 and text.strip():
                blocks.append(
                    {
                        "number": block_no,
                        "bbox": [x0, y0, x1, y1],
                        "text": text.strip(),
                    }
                )
        pages.append(
            {
                "page": page_index,
                "width": page.rect.width,
                "height": page.rect.height,
                "text": page.get_text("text").strip(),
                "blocks": blocks,
            }
        )

    output_path.write_text(json.dumps({"pages": pages}, ensure_ascii=False, indent=2), encoding="utf-8")
    return pages


def export_images(doc: fitz.Document, images_dir: Path) -> list[dict[str, Any]]:
    images_dir.mkdir(exist_ok=True)
    seen: set[int] = set()
    exported: list[dict[str, Any]] = []

    for page_index, page in enumerate(doc, start=1):
        for image_index, image in enumerate(page.get_images(full=True), start=1):
            xref = image[0]
            if xref in seen:
                continue
            seen.add(xref)

            data = doc.extract_image(xref)
            ext = data.get("ext", "bin")
            filename = f"page-{page_index:03d}-image-{image_index:03d}-xref-{xref}.{ext}"
            path = images_dir / filename
            path.write_bytes(data["image"])
            exported.append(
                {
                    "page": page_index,
                    "xref": xref,
                    "width": data.get("width"),
                    "height": data.get("height"),
                    "extension": ext,
                    "file": f"images/{filename}",
                }
            )

    return exported


def export_html(doc: fitz.Document, output_path: Path) -> None:
    body = []
    for page_index, page in enumerate(doc, start=1):
        body.append(f'<section class="pdf-page" data-page="{page_index}">')
        body.append(page.get_text("html"))
        body.append("</section>")

    output_path.write_text(
        "\n".join(
            [
                "<!doctype html>",
                '<html lang="pl">',
                "<head>",
                '<meta charset="utf-8">',
                "<title>PDF HTML Export</title>",
                "<style>body{font-family:Arial,sans-serif;margin:24px}.pdf-page{margin-bottom:48px;border-bottom:1px solid #ddd}</style>",
                "</head>",
                "<body>",
                *body,
                "</body>",
                "</html>",
            ]
        ),
        encoding="utf-8",
    )


def export_page_previews(doc: fitz.Document, pages_dir: Path) -> list[str]:
    pages_dir.mkdir(exist_ok=True)
    files: list[str] = []
    for page_index, page in enumerate(doc, start=1):
        pixmap = page.get_pixmap(matrix=fitz.Matrix(1.4, 1.4), alpha=False)
        filename = f"page-{page_index:03d}.png"
        pixmap.save(pages_dir / filename)
        files.append(f"pages/{filename}")
    return files


def redact_text(page: fitz.Page) -> None:
    for block in page.get_text("blocks"):
        x0, y0, x1, y1, text, _block_no, block_type = block[:7]
        if block_type == 0 and text.strip():
            page.add_redact_annot(fitz.Rect(x0, y0, x1, y1), fill=(1, 1, 1))
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_NONE)


def remove_images(page: fitz.Page) -> None:
    for image in page.get_images(full=True):
        xref = image[0]
        try:
            page.delete_image(xref)
        except Exception:
            for rect in page.get_image_rects(xref):
                page.add_redact_annot(rect, fill=(1, 1, 1))
            page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_REMOVE)


def create_variant(source_pdf: Path, target_pdf: Path, remove_text: bool, remove_image_layer: bool) -> None:
    doc = fitz.open(source_pdf)
    try:
        for page in doc:
            if remove_text:
                redact_text(page)
            if remove_image_layer:
                remove_images(page)
        doc.save(target_pdf, garbage=4, deflate=True)
    finally:
        doc.close()


def process_pdf(source_pdf: Path, result_dir: Path, original_name: str) -> dict[str, Any]:
    started_at = time.perf_counter()
    result_dir.mkdir(parents=True, exist_ok=True)
    original_pdf = result_dir / "original.pdf"
    shutil.copyfile(source_pdf, original_pdf)

    doc = fitz.open(original_pdf)
    try:
        metadata = {key: value for key, value in doc.metadata.items() if value}
        is_encrypted = doc.is_encrypted
        text_pages = export_text(doc, result_dir / "text.json")
        images = export_images(doc, result_dir / "images")
        export_html(doc, result_dir / "document.html")
        previews = export_page_previews(doc, result_dir / "pages")
        header = extract_header(text_pages)
        (result_dir / "header.txt").write_text(header, encoding="utf-8")

        variants_dir = result_dir / "variants"
        variants_dir.mkdir(exist_ok=True)
    finally:
        doc.close()

    variants = {
        "without_text": "variants/without-text.pdf",
        "without_images": "variants/without-images.pdf",
        "without_text_and_images": "variants/without-text-and-images.pdf",
    }
    create_variant(original_pdf, result_dir / variants["without_text"], True, False)
    create_variant(original_pdf, result_dir / variants["without_images"], False, True)
    create_variant(original_pdf, result_dir / variants["without_text_and_images"], True, True)

    manifest = {
        "id": result_dir.name,
        "original_name": original_name,
        "page_count": len(text_pages),
        "text_blocks": sum(len(page["blocks"]) for page in text_pages),
        "image_count": len(images),
        "header": header,
        "metadata": metadata,
        "diagnostics": {
            "is_encrypted": is_encrypted,
            "source_size_bytes": original_pdf.stat().st_size,
            "processing_seconds": round(time.perf_counter() - started_at, 2),
        },
        "files": {
            "original_pdf": "original.pdf",
            "text": "text.json",
            "html": "document.html",
            "header": "header.txt",
            "previews": previews,
            "images": images,
            "variants": variants,
        },
    }
    (result_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


@app.get("/")
def index():
    return render_template("index.html")


@app.post("/api/process")
def process():
    ensure_dirs()
    result_id = uuid.uuid4().hex
    upload_path = UPLOAD_DIR / f"{result_id}.pdf"
    original_name = "document.pdf"

    try:
        if "pdf" in request.files and request.files["pdf"].filename:
            uploaded = request.files["pdf"]
            original_name = safe_pdf_name(uploaded.filename)
            uploaded.save(upload_path)
        else:
            url = request.form.get("url", "").strip()
            if not url:
                return jsonify({"error": "Prześlij plik PDF albo podaj adres URL."}), 400
            original_name = safe_pdf_name(Path(url.split("?")[0]).name)
            download_pdf(url, upload_path)

        manifest = process_pdf(upload_path, OUTPUT_DIR / result_id, original_name)
        return jsonify(manifest)
    except Exception as exc:
        return jsonify({"error": str(exc)}), 400


@app.get("/outputs/<result_id>/<path:filename>")
def output_file(result_id: str, filename: str):
    return send_from_directory(OUTPUT_DIR / result_id, filename)


if __name__ == "__main__":
    ensure_dirs()
    app.run(host="127.0.0.1", port=5000, debug=False)
