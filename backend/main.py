import os
import re
import shutil
import asyncio
import io
import hmac
import logging
import psutil
import signal
import subprocess
import tempfile
import threading
import uuid
import zipfile

import openpyxl
import pdfplumber
import pypdfium2
from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pypdf import PageObject, PasswordType, PdfReader, PdfWriter, Transformation
from pypdf.generic import DecodedStreamObject, DictionaryObject, FloatObject, NameObject
from starlette.background import BackgroundTask

logger = logging.getLogger("konvert")

# The app never uses the interactive docs, so don't publish the API surface.
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Directories ─────────────────────────────────────────────────────────────
# KONVERT_TMP_DIR lets tests (and non-Linux hosts) use another scratch root.
TMP_ROOT = os.getenv("KONVERT_TMP_DIR", "/tmp")
UPLOAD_DIR = os.path.join(TMP_ROOT, "uploads")
OUTPUT_DIR = os.path.join(TMP_ROOT, "outputs")
PROFILE_DIR = os.path.join(TMP_ROOT, "lo_profiles")

os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(PROFILE_DIR, exist_ok=True)

# ── Limits & Auth ───────────────────────────────────────────────────────────
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024
CONVERSION_TIMEOUT_SECONDS = int(os.getenv("CONVERSION_TIMEOUT_SECONDS", "120"))
COPY_CHUNK_BYTES = 1024 * 1024
# Room for form boundaries and headers around the uploaded file.
MULTIPART_OVERHEAD_BYTES = 1024 * 1024
MAX_MERGE_FILES = int(os.getenv("MAX_MERGE_FILES", "50"))
MAX_SPLIT_FILES = int(os.getenv("MAX_SPLIT_FILES", "500"))
MAX_OCR_PAGES = int(os.getenv("MAX_OCR_PAGES", "50"))
# Each LibreOffice run takes hundreds of MB of RAM — cap how many run at once
# so a burst of requests can't exhaust the server.
conversion_slots = asyncio.Semaphore(int(os.getenv("MAX_CONCURRENT_CONVERSIONS", "2")))

# Optional shared secret. When set, every endpoint except /health requires
# the `X-Konvert-Key` header to match it.
API_KEY = os.getenv("KONVERT_API_KEY", "").strip()
PUBLIC_PATHS = {"/health"}


class LimitBodySize:
    """Stops oversized requests before their body is written to disk.

    save_upload() checks each file, but only after Starlette has already
    spooled the whole request. Refused bodies are read and thrown away, so
    the client gets the 413 instead of a dropped connection.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        files = MAX_MERGE_FILES if scope["path"] == "/merge-pdfs" else 1
        limit = files * MAX_UPLOAD_BYTES + MULTIPART_OVERHEAD_BYTES

        async def discard_rest(message):
            while message.get("more_body"):
                message = await receive()

        declared = dict(scope["headers"]).get(b"content-length", b"")
        if declared.isdigit() and int(declared) > limit:
            await discard_rest(await receive())
            return await too_large_response()(scope, receive, send)

        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            received += len(message.get("body", b""))
            if received > limit:
                await discard_rest(message)
                raise HTTPException(413)
            return message

        await self.app(scope, limited_receive, send)


# Registered before the API key check, so that check runs first.
app.add_middleware(LimitBodySize)


@app.exception_handler(413)
async def body_too_large(request: Request, exc: HTTPException):
    return too_large_response()


def error_response(status_code: int, error_code: str, message: str, resolution: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error_code": error_code, "message": message, "resolution": resolution},
    )


@app.middleware("http")
async def require_api_key(request: Request, call_next):
    if API_KEY and request.method != "OPTIONS" and request.url.path not in PUBLIC_PATHS:
        provided = request.headers.get("x-konvert-key", "")
        # Compare bytes: compare_digest raises TypeError on non-ASCII str.
        if not hmac.compare_digest(provided.encode(), API_KEY.encode()):
            return error_response(
                401,
                "4010_ERR_UNAUTHORIZED",
                "This server requires a valid API key.",
                "Enter the server's API key in Settings → Backend.",
            )
    return await call_next(request)


# Registered last so it wraps every response, including the 401 above.
@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    # Converted documents are private — never let a proxy or browser cache them.
    response.headers["Cache-Control"] = "no-store"
    return response


class UploadTooLarge(Exception):
    pass


def save_upload(upload: UploadFile, dest_path: str) -> None:
    """Streams an upload to disk, aborting once MAX_UPLOAD_BYTES is exceeded."""
    written = 0
    with open(dest_path, "wb") as out:
        while chunk := upload.file.read(COPY_CHUNK_BYTES):
            written += len(chunk)
            if written > MAX_UPLOAD_BYTES:
                raise UploadTooLarge()
            out.write(chunk)


def too_large_response() -> JSONResponse:
    return error_response(
        413,
        "4130_ERR_FILE_TOO_LARGE",
        f"The file exceeds the server limit of {MAX_UPLOAD_BYTES // (1024 * 1024)} MB.",
        "Choose a smaller file, or raise MAX_UPLOAD_MB on your server.",
    )


def safe_name(filename: str | None, default: str) -> str:
    return re.sub(r'[^a-zA-Z0-9.-]', '_', os.path.basename(filename or default))


def remove_if_exists(path: str | None) -> None:
    if path and os.path.exists(path):
        os.remove(path)


# ── Health Endpoints ────────────────────────────────────────────────────────
@app.get("/health")
async def health_check():
    return {"status": "ok", "auth_required": bool(API_KEY)}

@app.get("/health/details")
def health_details():
    """Sync so psutil.cpu_percent(interval=0.1) runs in a worker thread, not the event loop."""
    cpu_percent = psutil.cpu_percent(interval=0.1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    return {
        "status": "ok",
        "cpu_percent": cpu_percent,
        "memory_used_mb": memory.used // (1024 * 1024),
        "memory_total_mb": memory.total // (1024 * 1024),
        "disk_free_gb": disk.free // (1024 * 1024 * 1024)
    }

# ── PDF Merging Endpoint ───────────────────────────────────────────────────
@app.post("/merge-pdfs")
def merge_pdfs(files: list[UploadFile] = File(...)):
    """Merge multiple PDF files into a single PDF, returned in upload order.

    Sync on purpose: FastAPI runs it in a worker thread, so blocking disk I/O
    and PDF parsing don't stall every other request on the event loop.
    """
    if len(files) < 2:
        return error_response(
            400,
            "4002_ERR_TOO_FEW_FILES",
            "At least 2 PDF files are required for merging.",
            "Select 2 or more PDF files and try again.",
        )
    if len(files) > MAX_MERGE_FILES:
        return error_response(
            400,
            "4004_ERR_TOO_MANY_FILES",
            f"At most {MAX_MERGE_FILES} PDF files can be merged at once.",
            "Merge the files in smaller batches.",
        )

    saved_paths = []
    output_path = None
    success = False
    try:
        writer = PdfWriter()

        for upload in files:
            input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(upload.filename, 'file.pdf')}")
            saved_paths.append(input_path)
            save_upload(upload, input_path)

            reader = PdfReader(input_path)
            if reader.is_encrypted:
                return error_response(
                    400,
                    "4003_ERR_ENCRYPTED_PDF",
                    "One of the PDFs is password-protected.",
                    "Remove the password from the PDF and try again.",
                )
            for page in reader.pages:
                writer.add_page(page)

        output_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}_merged.pdf")
        with open(output_path, "wb") as out:
            writer.write(out)

        success = True
        return FileResponse(
            output_path,
            filename="merged.pdf",
            background=BackgroundTask(remove_if_exists, output_path)
        )

    except UploadTooLarge:
        return too_large_response()
    except Exception:
        logger.exception("PDF merge failed")
        return error_response(
            500,
            "5003_ERR_MERGE_FAILED",
            "Failed to merge the PDF files.",
            "One of the PDFs may be corrupted. Try re-saving it and merge again.",
        )
    finally:
        for p in saved_paths:
            remove_if_exists(p)
        if not success:
            remove_if_exists(output_path)

# ── PDF Splitting Endpoint ──────────────────────────────────────────────────
class InvalidPageRange(ValueError):
    pass


# Accepts "5" or "2-7"; an en dash ("2–7") works too.
PAGE_TOKEN = re.compile(r"^(\d+)(?:\s*[-–]\s*(\d+))?$")


def parse_page_ranges(spec: str, page_count: int) -> list[int]:
    """Turns "1-3, 5" into zero-based page indexes, in the order given.

    An empty spec selects every page. Duplicates are dropped. Raises
    InvalidPageRange with a user-facing message for bad syntax or pages
    outside 1..page_count.
    """
    spec = (spec or "").strip()
    if not spec:
        return list(range(page_count))

    indexes: list[int] = []
    seen: set[int] = set()
    for raw in spec.split(","):
        token = raw.strip()
        if not token:
            continue
        match = PAGE_TOKEN.match(token)
        if not match:
            raise InvalidPageRange(f'"{token}" is not a page number or range.')
        start = int(match.group(1))
        end = int(match.group(2) or start)
        if start < 1 or end < start:
            raise InvalidPageRange(f'"{token}" is not a valid range.')
        if end > page_count:
            raise InvalidPageRange(f"The document has only {page_count} page(s).")
        for page in range(start - 1, end):
            if page not in seen:
                seen.add(page)
                indexes.append(page)
    if not indexes:
        raise InvalidPageRange("No pages were selected.")
    return indexes


@app.post("/split-pdf")
def split_pdf(file: UploadFile = File(...), pages: str = "", mode: str = "single"):
    """Extracts pages from one PDF.

    mode=single returns one PDF with the selected pages (in the order given);
    mode=each returns a ZIP with one PDF per selected page (page_<n>.pdf).
    Sync for the same reason as merge_pdfs: it runs in a worker thread.
    """
    if mode not in ("single", "each"):
        return error_response(
            400,
            "4006_ERR_INVALID_SPLIT_MODE",
            "The requested split mode is unsupported.",
            'Use "single" or "each".',
        )

    input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(file.filename, 'file.pdf')}")
    output_path = None
    success = False
    try:
        save_upload(file, input_path)
        reader = PdfReader(input_path)
        if reader.is_encrypted:
            return error_response(
                400,
                "4003_ERR_ENCRYPTED_PDF",
                "The PDF is password-protected.",
                "Remove the password from the PDF and try again.",
            )

        try:
            indexes = parse_page_ranges(pages, len(reader.pages))
        except InvalidPageRange as e:
            return error_response(
                400,
                "4005_ERR_INVALID_PAGE_RANGE",
                str(e),
                'Enter pages like "1-3, 5", or leave the field empty for all pages.',
            )

        if mode == "single":
            writer = PdfWriter()
            for index in indexes:
                writer.add_page(reader.pages[index])
            output_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}_split.pdf")
            with open(output_path, "wb") as out:
                writer.write(out)
            media_type, filename = "application/pdf", "split.pdf"
        else:
            if len(indexes) > MAX_SPLIT_FILES:
                return error_response(
                    400,
                    "4007_ERR_TOO_MANY_PAGES",
                    f"At most {MAX_SPLIT_FILES} pages can be extracted as separate files at once.",
                    "Select fewer pages, or extract them into one PDF instead.",
                )
            output_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}_pages.zip")
            page_bytes = io.BytesIO()
            with zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as archive:
                for index in indexes:
                    writer = PdfWriter()
                    writer.add_page(reader.pages[index])
                    # pypdf needs a seekable stream; zip entries aren't.
                    page_bytes.seek(0)
                    page_bytes.truncate(0)
                    writer.write(page_bytes)
                    archive.writestr(f"page_{index + 1}.pdf", page_bytes.getvalue())
            media_type, filename = "application/zip", "pages.zip"

        success = True
        return FileResponse(
            output_path,
            media_type=media_type,
            filename=filename,
            background=BackgroundTask(remove_if_exists, output_path),
        )

    except UploadTooLarge:
        return too_large_response()
    except Exception:
        logger.exception("PDF split failed")
        return error_response(
            500,
            "5005_ERR_SPLIT_FAILED",
            "Failed to split the PDF.",
            "The PDF may be corrupted. Try re-saving it and split again.",
        )
    finally:
        remove_if_exists(input_path)
        if not success:
            remove_if_exists(output_path)

# ── Shared helpers for single-PDF tools ─────────────────────────────────────
def read_upload_pdf(file: UploadFile, input_path: str):
    """Saves the upload and opens it. Returns (reader, None) or (None, error response)."""
    save_upload(file, input_path)
    return open_pdf(input_path)


def open_pdf(input_path: str):
    """Returns (reader, None), or (None, error response) if it is password-protected."""
    reader = PdfReader(input_path)
    if reader.is_encrypted:
        return None, error_response(
            400,
            "4003_ERR_ENCRYPTED_PDF",
            "The PDF is password-protected.",
            "Remove the password from the PDF and try again.",
        )
    return reader, None


def pdf_file_response(writer: PdfWriter, filename: str) -> FileResponse:
    output_path = os.path.join(OUTPUT_DIR, f"{uuid.uuid4()}_{filename}")
    try:
        with open(output_path, "wb") as out:
            writer.write(out)
    except Exception:
        remove_if_exists(output_path)
        raise
    return FileResponse(
        output_path,
        media_type="application/pdf",
        filename=filename,
        background=BackgroundTask(remove_if_exists, output_path),
    )


def invalid_pages_response(message: str) -> JSONResponse:
    return error_response(
        400,
        "4005_ERR_INVALID_PAGE_RANGE",
        message,
        "Check the page selection and try again.",
    )


# ── PDF Organize Endpoint (reorder / rotate / remove) ──────────────────────
def parse_order(spec: str, page_count: int) -> list[int]:
    """"3,1,2" → zero-based indexes. Every number must be a page; no repeats."""
    tokens = [t.strip() for t in (spec or "").split(",") if t.strip()]
    if not tokens:
        raise InvalidPageRange("Keep at least one page.")
    indexes: list[int] = []
    for token in tokens:
        if not token.isdigit():
            raise InvalidPageRange(f'"{token}" is not a page number.')
        page = int(token)
        if not 1 <= page <= page_count:
            raise InvalidPageRange(f"The document has only {page_count} page(s).")
        if page - 1 in indexes:
            raise InvalidPageRange(f"Page {page} is listed twice.")
        indexes.append(page - 1)
    return indexes


def parse_rotations(spec: str, page_count: int) -> dict[int, int]:
    """"1:90,3:180" → {0: 90, 2: 180}. Angles are clockwise multiples of 90."""
    rotations: dict[int, int] = {}
    for raw in (spec or "").split(","):
        token = raw.strip()
        if not token:
            continue
        page_s, _, angle_s = token.partition(":")
        try:
            page, angle = int(page_s), int(angle_s)
        except ValueError:
            raise InvalidPageRange(f'"{token}" is not a rotation like "2:90".')
        if not 1 <= page <= page_count:
            raise InvalidPageRange(f"The document has only {page_count} page(s).")
        if angle % 90 != 0:
            raise InvalidPageRange("Pages can only be rotated in steps of 90°.")
        rotations[page - 1] = angle % 360
    return rotations


@app.post("/organize-pdf")
def organize_pdf(file: UploadFile = File(...), order: str = "", rotate: str = ""):
    """Rebuilds a PDF with pages in `order` (1-based, comma-separated; pages
    left out are removed), each rotated clockwise per `rotate` ("2:90,3:180",
    keyed by original page number). Lossless: pages are copied, not rendered."""
    input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(file.filename, 'file.pdf')}")
    try:
        reader, error = read_upload_pdf(file, input_path)
        if error:
            return error
        try:
            indexes = parse_order(order, len(reader.pages))
            rotations = parse_rotations(rotate, len(reader.pages))
        except InvalidPageRange as e:
            return invalid_pages_response(str(e))

        writer = PdfWriter()
        for index in indexes:
            page = writer.add_page(reader.pages[index])
            if rotations.get(index):
                page.rotate(rotations[index])
        return pdf_file_response(writer, "organized.pdf")

    except UploadTooLarge:
        return too_large_response()
    except Exception:
        logger.exception("PDF organize failed")
        return error_response(
            500,
            "5006_ERR_ORGANIZE_FAILED",
            "Failed to reorganize the PDF.",
            "The PDF may be corrupted. Try re-saving it and try again.",
        )
    finally:
        remove_if_exists(input_path)


# ── PDF Stamp Endpoint (watermark / page numbers) ──────────────────────────
# Helvetica glyph widths (1/1000 em) for printable ASCII, from the standard
# AFM metrics; used to centre text. Other Latin-1 characters use 556.
_HELVETICA = dict(zip(
    " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~",
    [278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
     556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
     1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
     667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
     333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
     556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584],
))

NUMBER_FORMATS = {
    "page_of_total": "Page {n} of {total}",
    "slash": "{n} / {total}",
    "plain": "{n}",
}
MAX_WATERMARK_CHARS = 60
WATERMARK_OPACITY = 0.18


def text_width(text: str, size: float) -> float:
    return sum(_HELVETICA.get(c, 556) for c in text) * size / 1000


def check_stamp_text(text: str) -> None:
    """The built-in Helvetica font only covers Latin-1 (roadmap risk #4)."""
    if len(text) > MAX_WATERMARK_CHARS:
        raise InvalidPageRange(f"Keep the watermark under {MAX_WATERMARK_CHARS} characters.")
    for ch in text:
        code = ord(ch)
        if not (0x20 <= code <= 0x7E or 0xA0 <= code <= 0xFF):
            raise InvalidPageRange("Watermarks support Latin letters, digits and punctuation only.")


def pdf_text(text: str) -> bytes:
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return b"(" + escaped.encode("latin-1") + b")"


def _stamp_resources() -> DictionaryObject:
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
        NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
    })
    gstate = DictionaryObject({
        NameObject("/Type"): NameObject("/ExtGState"),
        NameObject("/ca"): FloatObject(WATERMARK_OPACITY),
    })
    return DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/KF"): font}),
        NameObject("/ExtGState"): DictionaryObject({NameObject("/KGS"): gstate}),
    })


def stamp_overlay(width: float, height: float, left: float, bottom: float,
                  watermark: str, number_text: str, position: str,
                  resources: DictionaryObject | None = None) -> PageObject:
    ops: list[bytes] = [f"q 1 0 0 1 {left:.2f} {bottom:.2f} cm".encode()]
    if watermark:
        size = max(18.0, min(96.0, 1.25 * min(width, height) / max(len(watermark), 1)))
        w = text_width(watermark, size)
        c = s = 0.7071
        # Start point so the rotated text is centred on the page.
        x0 = width / 2 - c * w / 2 + s * size / 3
        y0 = height / 2 - s * w / 2 - c * size / 3
        ops.append(
            f"q /KGS gs 0.45 0.45 0.45 rg BT /KF {size:.2f} Tf "
            f"{c} {s} {-s} {c} {x0:.2f} {y0:.2f} Tm ".encode()
            + pdf_text(watermark) + b" Tj ET Q"
        )
    if number_text:
        size = 10.0
        w = text_width(number_text, size)
        x = (width - w) / 2 if position == "center" else width - w - 36
        ops.append(
            f"q 0.2 0.2 0.2 rg BT /KF {size:.0f} Tf {x:.2f} 24 Td ".encode()
            + pdf_text(number_text) + b" Tj ET Q"
        )
    ops.append(b"Q")

    overlay = PageObject.create_blank_page(width=width + left, height=height + bottom)
    overlay[NameObject("/Resources")] = resources if resources is not None else _stamp_resources()
    stream = DecodedStreamObject()
    stream.set_data(b"\n".join(ops))
    overlay[NameObject("/Contents")] = stream
    return overlay


@app.post("/stamp-pdf")
def stamp_pdf(file: UploadFile = File(...), watermark: str = "", numbers: str = "none",
              position: str = "center"):
    """Adds a diagonal text watermark and/or page numbers to every page.

    numbers: none | page_of_total ("Page 2 of 9") | slash ("2 / 9") | plain ("2").
    position (page numbers): center | right. Text is vector, not rasterized.
    """
    watermark = (watermark or "").strip()
    if numbers != "none" and numbers not in NUMBER_FORMATS:
        return error_response(400, "4009_ERR_INVALID_STAMP", "Unknown page number style.",
                              f"Use one of: none, {', '.join(NUMBER_FORMATS)}.")
    if position not in ("center", "right"):
        return error_response(400, "4009_ERR_INVALID_STAMP", "Unknown page number position.",
                              'Use "center" or "right".')
    if not watermark and numbers == "none":
        return error_response(400, "4009_ERR_INVALID_STAMP", "Nothing to add.",
                              "Enter a watermark or choose a page number style.")
    try:
        check_stamp_text(watermark)
    except InvalidPageRange as e:
        return error_response(400, "4008_ERR_UNSUPPORTED_TEXT", str(e),
                              "Use plain Latin text, e.g. CONFIDENTIAL or DRAFT.")

    input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(file.filename, 'file.pdf')}")
    try:
        reader, error = read_upload_pdf(file, input_path)
        if error:
            return error

        writer = PdfWriter(clone_from=reader)
        total = len(writer.pages)
        resources = _stamp_resources()
        overlay_cache: dict[tuple[float, float, float, float], PageObject] = {}
        for i, page in enumerate(writer.pages):
            # Bake /Rotate into the content so the stamp is upright on screen.
            page.transfer_rotation_to_content()
            # The crop box is the visible part of the page (the media box if unset).
            box = page.cropbox
            dims = (float(box.width), float(box.height), float(box.left), float(box.bottom))
            if numbers == "none":
                overlay = overlay_cache.get(dims)
                if overlay is None:
                    overlay = stamp_overlay(*dims, watermark, "", position, resources=resources)
                    overlay_cache[dims] = overlay
            else:
                number_text = NUMBER_FORMATS[numbers].format(n=i + 1, total=total)
                overlay = stamp_overlay(*dims, watermark, number_text, position, resources=resources)
            page.merge_page(overlay)
        return pdf_file_response(writer, "stamped.pdf")

    except UploadTooLarge:
        return too_large_response()
    except Exception:
        logger.exception("PDF stamp failed")
        return error_response(
            500,
            "5007_ERR_STAMP_FAILED",
            "Failed to add the watermark or page numbers.",
            "The PDF may be corrupted. Try re-saving it and try again.",
        )
    finally:
        remove_if_exists(input_path)


# ── Shared helpers for heavy PDF jobs ───────────────────────────────────────
class NothingFound(Exception):
    """The PDF is fine but has nothing for this tool. Args: message, resolution."""


def nothing_found_response(e: NothingFound) -> JSONResponse:
    return error_response(400, "4011_ERR_NOTHING_FOUND", *e.args)


async def run_pdf_job(name: str, file: UploadFile, job, error_code: str, message: str):
    """Runs a heavy job in a worker thread, sharing LibreOffice's limit on
    how many run at once, and cleans up its input."""
    input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(file.filename, 'file.pdf')}")
    try:
        async with conversion_slots:
            return await asyncio.to_thread(job, input_path)
    except UploadTooLarge:
        return too_large_response()
    except NothingFound as e:
        return nothing_found_response(e)
    except Exception:
        logger.exception("PDF %s failed", name)
        return error_response(500, error_code, message,
                              "The PDF may be corrupted. Try re-saving it and try again.")
    finally:
        remove_if_exists(input_path)


# ── PDF Compress Endpoint ───────────────────────────────────────────────────
# level → (longest image edge in pixels, JPEG quality). On a scanned A4 page
# these are about 170 and 120 dpi, so small print stays readable.
COMPRESS_LEVELS = {"balanced": (2000, 75), "small": (1400, 50)}


def shrink_images(writer: PdfWriter, max_edge: int, quality: int) -> None:
    """Re-encodes photos and scans as smaller JPEGs, where that saves space."""
    seen: set[int] = set()
    for page in writer.pages:
        for key in page.images.keys():
            try:
                image = page.images[key]
                ref = image.indirect_reference
                if ref is None or ref.idnum in seen:  # inline, or already done
                    continue
                seen.add(ref.idnum)
                stream = ref.get_object()
                # JPEG has no transparency, and black-and-white scans are
                # already smaller than any JPEG of them.
                if any(k in stream for k in ("/SMask", "/Mask", "/ImageMask", "/Decode")):
                    continue
                picture = image.image
                if picture is None or picture.mode not in ("L", "P", "RGB"):
                    continue
                if picture.mode == "P":
                    picture = picture.convert("RGB")
                picture.thumbnail((max_edge, max_edge))
                encoded = io.BytesIO()
                picture.save(encoded, "JPEG", quality=quality)
                if encoded.tell() < len(stream._data):
                    image.replace(picture, quality=quality)
            except Exception:
                logger.warning("Left an image as it was", exc_info=True)


def compress_file(file: UploadFile, input_path: str, level: str):
    reader, error = read_upload_pdf(file, input_path)
    if error:
        return error
    writer = PdfWriter(clone_from=reader)
    shrink_images(writer, *COMPRESS_LEVELS[level])
    for page in writer.pages:
        page.compress_content_streams()
    writer.compress_identical_objects()
    response = pdf_file_response(writer, "compressed.pdf")
    if os.path.getsize(response.path) >= os.path.getsize(input_path):
        shutil.copyfile(input_path, response.path)  # never hand back a bigger file
    return response


@app.post("/compress-pdf")
async def compress_pdf(file: UploadFile = File(...), level: str = "balanced"):
    """Shrinks a PDF by re-encoding its images; text stays text."""
    if level not in COMPRESS_LEVELS:
        return error_response(400, "4014_ERR_INVALID_LEVEL", "Unknown compression level.",
                              f"Use one of: {', '.join(COMPRESS_LEVELS)}.")
    return await run_pdf_job(
        "compress", file, lambda path: compress_file(file, path, level),
        "5008_ERR_COMPRESS_FAILED", "Failed to compress the PDF.",
    )


# ── PDF Password Endpoints ──────────────────────────────────────────────────
# Passwords arrive as form fields: query strings end up in proxy logs.
MAX_PASSWORD_BYTES = 127  # limit of PDF's AES-256 encryption


@app.post("/protect-pdf")
def protect_pdf(file: UploadFile = File(...), password: str = Form("")):
    """Encrypts a PDF with AES-256, so it needs `password` to open."""
    if not password or len(password.encode()) > MAX_PASSWORD_BYTES:
        return error_response(400, "4012_ERR_INVALID_PASSWORD", "This password can't be used.",
                              f"Enter 1 to {MAX_PASSWORD_BYTES} characters.")
    input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(file.filename, 'file.pdf')}")
    try:
        reader, error = read_upload_pdf(file, input_path)
        if error:
            return error
        writer = PdfWriter(clone_from=reader)
        writer.encrypt(password, algorithm="AES-256")
        return pdf_file_response(writer, "protected.pdf")
    except UploadTooLarge:
        return too_large_response()
    except Exception:
        logger.exception("PDF protect failed")
        return error_response(500, "5009_ERR_PROTECT_FAILED", "Failed to add the password.",
                              "The PDF may be corrupted. Try re-saving it and try again.")
    finally:
        remove_if_exists(input_path)


@app.post("/unlock-pdf")
def unlock_pdf(file: UploadFile = File(...), password: str = Form("")):
    """Removes the password, given the password that opens the PDF."""
    input_path = os.path.join(UPLOAD_DIR, f"{uuid.uuid4()}_{safe_name(file.filename, 'file.pdf')}")
    try:
        save_upload(file, input_path)
        reader = PdfReader(input_path)
        if not reader.is_encrypted:
            return error_response(400, "4011_ERR_NOTHING_FOUND", "This PDF has no password.",
                                  "You can already open and edit it.")
        if reader.decrypt(password) == PasswordType.NOT_DECRYPTED:
            return error_response(400, "4013_ERR_WRONG_PASSWORD", "The password is not correct.",
                                  "Check capital letters and try again.")
        return pdf_file_response(PdfWriter(clone_from=reader), "unlocked.pdf")
    except UploadTooLarge:
        return too_large_response()
    except Exception:
        logger.exception("PDF unlock failed")
        return error_response(500, "5010_ERR_UNLOCK_FAILED", "Failed to remove the password.",
                              "The PDF may be corrupted, or use an unsupported kind of protection.")
    finally:
        remove_if_exists(input_path)


# ── Searchable PDF Endpoint (OCR) ───────────────────────────────────────────
OCR_DPI = 300
MAX_OCR_PIXELS = 5000  # longest edge, so poster-sized pages don't exhaust memory
pdfium_lock = threading.Lock()  # PDFium is not thread-safe


def ocr_page(source: str, index: int, workdir: str) -> PageObject:
    """Reads one page with Tesseract. Returns a page holding only invisible text."""
    image_path = os.path.join(workdir, "page.png")
    with pdfium_lock:
        document = pypdfium2.PdfDocument(source)
        try:
            page = document[index]
            scale = min(OCR_DPI / 72, MAX_OCR_PIXELS / max(page.get_size()))
            page.render(scale=scale).to_pil().save(image_path)
        finally:
            document.close()
    # shortcut: English model only (reads most Latin text), install more tesseract-ocr-* packages and pass -l when users need other scripts.
    subprocess.run(
        ["tesseract", image_path, os.path.join(workdir, "text"),
         "--dpi", str(round(scale * 72)), "-c", "textonly_pdf=1", "pdf"],
        check=True, capture_output=True, timeout=CONVERSION_TIMEOUT_SECONDS,
    )
    with open(os.path.join(workdir, "text.pdf"), "rb") as f:
        return PdfReader(io.BytesIO(f.read())).pages[0]


def make_searchable(file: UploadFile, input_path: str):
    reader, error = read_upload_pdf(file, input_path)
    if error:
        return error
    writer = PdfWriter(clone_from=reader)
    scanned = [i for i, page in enumerate(writer.pages) if not page.extract_text().strip()]
    if not scanned:
        raise NothingFound("This PDF already has text you can search.", "There is nothing to do.")
    if len(scanned) > MAX_OCR_PAGES:
        return error_response(
            400, "4007_ERR_TOO_MANY_PAGES",
            f"At most {MAX_OCR_PAGES} scanned pages can be read at once.",
            "Split the PDF first, or raise MAX_OCR_PAGES on your server.",
        )
    with tempfile.TemporaryDirectory(dir=UPLOAD_DIR) as workdir:
        for index in scanned:
            text = ocr_page(input_path, index, workdir)
            page = writer.pages[index]
            # The image was rendered upright and cropped, so match that here.
            page.transfer_rotation_to_content()
            box = page.cropbox
            page.merge_transformed_page(text, Transformation().scale(
                float(box.width / text.mediabox.width), float(box.height / text.mediabox.height),
            ).translate(float(box.left), float(box.bottom)))
    return pdf_file_response(writer, "searchable.pdf")


@app.post("/searchable-pdf")
async def searchable_pdf(file: UploadFile = File(...)):
    """Adds an invisible text layer to scanned pages; pages with text are kept."""
    return await run_pdf_job(
        "OCR", file, lambda path: make_searchable(file, path),
        "5011_ERR_OCR_FAILED", "Failed to read the scanned pages.",
    )


# ── PDF → TXT / XLSX (LibreOffice can't do these from a PDF) ────────────────
# "007" and 16+ digit numbers stay text: Excel would change them.
PLAIN_NUMBER = re.compile(r"-?(0|[1-9]\d{0,14})(\.\d+)?")


def pdf_to_txt(input_path: str, output_path: str) -> None:
    pages = [page.extract_text().strip() for page in PdfReader(input_path).pages]
    if not any(pages):
        raise NothingFound("This PDF has no text, only pictures of it.",
                           "Use Searchable PDF first, then try again.")
    with open(output_path, "w", encoding="utf-8") as out:
        out.write("\n\n".join(pages) + "\n")


def pdf_to_xlsx(input_path: str, output_path: str) -> None:
    """One sheet per table. Only tables with drawn lines are recognized."""
    book = openpyxl.Workbook()
    book.remove(book.active)
    with pdfplumber.open(input_path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            for n, table in enumerate(page.extract_tables(), start=1):
                sheet = book.create_sheet(f"Page {number}" + (f" ({n})" if n > 1 else ""))
                for r, row in enumerate(table, start=1):
                    for c, value in enumerate(row, start=1):
                        if not value:
                            continue
                        text = openpyxl.cell.cell.ILLEGAL_CHARACTERS_RE.sub("", value)
                        cell = sheet.cell(r, c)
                        if PLAIN_NUMBER.fullmatch(text):
                            cell.value = float(text) if "." in text else int(text)
                        else:
                            cell.value = text
                            cell.data_type = "s"  # never a formula, even if it starts with "="
            page.close()
    if not book.sheetnames:
        raise NothingFound("No tables were found in this PDF.",
                           "Only tables with visible lines can be read. Scans need Searchable PDF first.")
    book.save(output_path)


PDF_EXTRACTORS = {"txt": pdf_to_txt, "xlsx": pdf_to_xlsx}


def stop_process(process) -> None:
    """`libreoffice` only launches the real program, so stop its whole group."""
    try:
        if hasattr(os, "killpg"):
            os.killpg(process.pid, signal.SIGKILL)
        else:  # Windows, development only
            process.kill()
    except ProcessLookupError:
        pass  # it ended by itself in the meantime


# ── Document Conversion Endpoint ─────────────────────────────────────────────
VALID_TARGETS = ["pdf", "docx", "doc", "odt", "rtf", "txt", "xlsx", "jpg", "png"]

@app.post("/convert")
async def convert_file(file: UploadFile = File(...), target_format: str = "pdf"):
    # 1. Validate before touching the disk
    if target_format not in VALID_TARGETS:
        return error_response(
            400,
            "4001_ERR_INVALID_FORMAT",
            "The requested format is unsupported.",
            f"Please choose from: {', '.join(VALID_TARGETS)}",
        )

    request_id = str(uuid.uuid4())
    # Folders per request, so the file keeps its own name: LibreOffice prints
    # it on pages made from CSV files. No leading dots: ".." is a folder.
    input_dir = os.path.join(UPLOAD_DIR, request_id)
    output_dir = os.path.join(OUTPUT_DIR, request_id)
    input_filename = safe_name(file.filename, "upload").lstrip(".") or "upload"
    input_path = os.path.join(input_dir, input_filename)
    output_path = os.path.join(output_dir, f"{os.path.splitext(input_filename)[0]}.{target_format}")
    # Each conversion gets its own LibreOffice profile so concurrent requests
    # don't fight over the profile lock.
    profile_path = os.path.join(PROFILE_DIR, request_id)

    success = False
    try:
        os.mkdir(input_dir)
        os.mkdir(output_dir)
        # 2. Save uploaded file (off the event loop — it's blocking I/O)
        await asyncio.to_thread(save_upload, file, input_path)

        from_pdf = input_path.lower().endswith(".pdf") and target_format != "pdf"
        if from_pdf:
            # LibreOffice would wait for a password until the timeout.
            _, error = await asyncio.to_thread(open_pdf, input_path)
            if error:
                return error
            if target_format in PDF_EXTRACTORS:
                async with conversion_slots:
                    await asyncio.to_thread(PDF_EXTRACTORS[target_format], input_path, output_path)
                success = True
                return FileResponse(
                    output_path,
                    filename=f"converted.{target_format}",
                    background=BackgroundTask(shutil.rmtree, output_dir, ignore_errors=True),
                )

        # 3. Run LibreOffice (headless)
        cmd = [
            "libreoffice",
            f"-env:UserInstallation=file://{profile_path}",
            "--headless",
            "--norestore",
            # Without this, PDFs open as drawings, which can't become documents.
            *(["--infilter=writer_pdf_import"] if from_pdf and target_format in ("docx", "doc", "odt", "rtf") else []),
            "--convert-to", target_format,
            "--outdir", output_dir,
            # No "--" separator: soffice rejects it ("Error in option: --",
            # exit 1) and every conversion failed. input_path is absolute
            # (UPLOAD_DIR/<uuid>/name), so it can never be read as an option.
            input_path
        ]

        timed_out = False
        async with conversion_slots:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )
            try:
                _, stderr = await asyncio.wait_for(process.communicate(), timeout=CONVERSION_TIMEOUT_SECONDS)
            except asyncio.TimeoutError:
                stop_process(process)
                await process.wait()
                timed_out = True

        if timed_out:
            return error_response(
                504,
                "5004_ERR_CONVERSION_TIMEOUT",
                f"The document took longer than {CONVERSION_TIMEOUT_SECONDS} seconds to convert.",
                "The file may be password-protected, very large, or corrupted.",
            )

        if process.returncode != 0:
            logger.error("Conversion failed: %s", stderr.decode(errors="replace"))
            return error_response(
                500,
                "5001_ERR_CONVERSION_CRASH",
                "The document processor crashed while attempting to convert your file.",
                "Your document may be corrupted, encrypted with a password, or contain unsupported macros.",
            )

        # 4. Find output file
        if not os.path.exists(output_path):
            return error_response(
                500,
                "5002_ERR_OUTPUT_MISSING",
                "The conversion completed, but the output file could not be located.",
                "Please try converting the file again or contact support.",
            )

        # 5. Return file
        success = True
        return FileResponse(
            output_path,
            filename=f"converted.{target_format}",
            background=BackgroundTask(shutil.rmtree, output_dir, ignore_errors=True)
        )

    except UploadTooLarge:
        return too_large_response()
    except NothingFound as e:
        return nothing_found_response(e)
    except Exception:
        logger.exception("Conversion failed with an unexpected error")
        return error_response(
            500,
            "5000_ERR_INTERNAL_SERVER",
            "An unexpected server error occurred during conversion.",
            "Please try again. If it keeps happening, check the server logs.",
        )
    finally:
        shutil.rmtree(input_dir, ignore_errors=True)
        shutil.rmtree(profile_path, ignore_errors=True)
        # Cleanup leaked output on crash
        if not success:
            shutil.rmtree(output_dir, ignore_errors=True)
