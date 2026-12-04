from io import BytesIO
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import require_staff_or_admin
from app.models.uploaded_file import UploadedFile
from app.models.user import User

router = APIRouter(prefix="/uploads", tags=["Uploads"])

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_IMAGE_DIMENSION = 1024


def _optimize_image(content: bytes, ext: str, content_type: str) -> tuple[bytes, str, str]:
    """Resize/compress large images cleanly so PostgreSQL storage stays compact."""
    try:
        from PIL import Image, ImageOps

        with Image.open(BytesIO(content)) as img:
            img = ImageOps.exif_transpose(img)
            resized = max(img.size) > MAX_IMAGE_DIMENSION
            if resized:
                img.thumbnail((MAX_IMAGE_DIMENSION, MAX_IMAGE_DIMENSION), Image.Resampling.LANCZOS)

            buf = BytesIO()
            if ext in {".jpg", ".jpeg"} or content_type == "image/jpeg":
                if img.mode not in ("RGB", "L"):
                    img = img.convert("RGB")
                img.save(buf, format="JPEG", quality=84, optimize=True)
                optimized = buf.getvalue()
                if resized or len(optimized) < len(content):
                    return optimized, ".jpg", "image/jpeg"
            elif ext == ".webp" or content_type == "image/webp":
                img.save(buf, format="WEBP", quality=84, method=4)
                optimized = buf.getvalue()
                if resized or len(optimized) < len(content):
                    return optimized, ".webp", "image/webp"
            elif ext == ".png" or content_type == "image/png":
                img.save(buf, format="PNG", optimize=True)
                optimized = buf.getvalue()
                if resized or len(optimized) < len(content):
                    return optimized, ".png", "image/png"
    except Exception:
        # Never block upload if Pillow isn't able to re-encode an unusual valid image
        pass
    return content, ext, content_type


def serve_uploaded_file_response(filename: str, db: Session) -> Response:
    safe_name = Path(filename).name
    if not safe_name or safe_name != filename:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")

    record = db.query(UploadedFile).filter(UploadedFile.filename == safe_name).first()
    if record:
        return Response(
            content=record.data,
            media_type=record.content_type,
            headers={"Cache-Control": "public, max-age=31536000, immutable"},
        )

    # Fallback for any legacy local-disk uploads
    disk_path = settings.upload_path / safe_name
    if disk_path.is_file():
        suffix = disk_path.suffix.lower()
        media_type = (
            "image/png"
            if suffix == ".png"
            else "image/webp"
            if suffix == ".webp"
            else "image/jpeg"
        )
        return Response(
            content=disk_path.read_bytes(),
            media_type=media_type,
            headers={"Cache-Control": "public, max-age=31536000, immutable"},
        )

    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")


@router.post("/photo")
async def upload_photo(
    file: UploadFile = File(...),
    current_user: User = Depends(require_staff_or_admin),
    db: Session = Depends(get_db),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS or file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only JPG, PNG, and WEBP image files are allowed",
        )

    content = await file.read()
    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit",
        )

    final_bytes, final_ext, final_content_type = _optimize_image(content, ext, file.content_type)
    filename = f"{uuid.uuid4().hex}{final_ext}"

    db_file = UploadedFile(
        filename=filename,
        original_filename=(file.filename or "")[:255],
        content_type=final_content_type,
        size_bytes=len(final_bytes),
        data=final_bytes,
        uploaded_by_user_id=current_user.id,
    )
    db.add(db_file)
    db.commit()

    return {"url": f"/api/v1/uploads/{filename}", "filename": filename, "size_bytes": len(final_bytes)}


@router.get("/{filename}")
def get_uploaded_photo(filename: str, db: Session = Depends(get_db)):
    return serve_uploaded_file_response(filename, db)
