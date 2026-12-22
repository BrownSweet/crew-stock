from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from zhangzui.api.deps import get_db, require_member, require_user
from zhangzui.core.errors import AppError
from zhangzui.modules.auth.models import User
from zhangzui.modules.files.models import FileRecord
from zhangzui.modules.files.service import parse, public_file, resolve_path

router = APIRouter(prefix="/files", tags=["文件"])


@router.get("", dependencies=[Depends(require_user)])
def list_files(offset: int = 0, db=Depends(get_db)):
    if offset < 0:
        raise AppError("invalid_offset", "分页位置非法")
    return [
        public_file(row)
        for row in db.scalars(
            select(FileRecord).order_by(FileRecord.created_at.desc()).offset(offset).limit(50)
        )
    ]


@router.post("", status_code=201)
async def upload(
    request: Request,
    file: UploadFile,
    user: User = Depends(require_member),
    db=Depends(get_db),
):
    settings = request.app.state.settings
    chunks, size = [], 0
    try:
        while chunk := await file.read(65536):
            size += len(chunk)
            if size > settings.max_upload_bytes:
                raise AppError("file_too_large", "文件超过上传大小限制", 413)
            chunks.append(chunk)
    finally:
        await file.close()
    filename = Path((file.filename or "file").replace("\\", "/")).name[:255]
    content = b"".join(chunks)
    kind, content_type, text, digest, page_count = await run_in_threadpool(
        parse, filename, content, settings.max_input_chars
    )
    file_id = str(uuid4())
    stored = f"{file_id}{Path(filename).suffix.lower()}"
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    path = resolve_path(settings.upload_dir, stored)
    path.write_bytes(content)
    row = FileRecord(
        id=file_id,
        filename=filename,
        stored_path=stored,
        kind=kind,
        content_type=content_type,
        sha256=digest,
        size_bytes=size,
        page_count=page_count,
        extracted_text=text,
        uploaded_by=user.id,
    )
    try:
        db.add(row)
        db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return public_file(row)


@router.get("/{file_id}/download", dependencies=[Depends(require_user)])
def download(file_id: str, request: Request, inline: bool = False, db=Depends(get_db)):
    row = db.get(FileRecord, file_id)
    if not row:
        raise AppError("not_found", "文件不存在", 404)
    path = resolve_path(request.app.state.settings.upload_dir, row.stored_path)
    if not path.is_file():
        raise AppError("file_missing", "文件内容缺失，请检查上传卷", 404)
    return FileResponse(
        path,
        media_type=row.content_type,
        filename=row.filename,
        content_disposition_type="inline" if inline and row.kind == "image" else "attachment",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "no-store"},
    )
