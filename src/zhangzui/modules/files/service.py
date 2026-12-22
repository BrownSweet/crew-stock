import base64
import hashlib
from html.parser import HTMLParser
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from PIL import Image

from zhangzui.core.errors import AppError

KINDS = {
    ".txt": "text",
    ".md": "text",
    ".csv": "text",
    ".tsv": "text",
    ".json": "text",
    ".html": "html",
    ".htm": "html",
    ".pdf": "pdf",
    ".docx": "docx",
    ".xlsx": "xlsx",
    ".png": "image",
    ".jpg": "image",
    ".jpeg": "image",
    ".webp": "image",
}

MIMES = {
    "text": "text/plain",
    "html": "text/html",
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
}


class TextParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden += 1
        if tag in {"p", "br", "div", "li", "h1", "h2", "h3", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def resolve_path(root: Path, stored: str) -> Path:
    root = root.resolve()
    path = (root / stored).resolve()
    if root == path or root not in path.parents:
        raise AppError("invalid_path", "文件路径非法")
    return path


def image_to_data_url(raw: bytes, max_side: int = 2048) -> str:
    with Image.open(BytesIO(raw)) as im:
        im.load()
        if im.width > max_side or im.height > max_side:
            im.thumbnail((max_side, max_side))
        out = BytesIO()
        im.convert("RGB").save(out, format="JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()


def render_pdf_pages(raw: bytes, start_page: int = 1, end_page: int = 5) -> list[dict]:
    """使用 pypdfium2 渲染指定 PDF 页为图文对，供 Phase 2 多模态财报/研报精读使用。"""
    import pypdfium2 as pdfium

    if start_page < 1 or end_page < start_page or end_page - start_page >= 20:
        raise AppError("invalid_page_range", "单次最多渲染连续 20 页，页码从 1 开始")
    pages: list[dict] = []
    with pdfium.PdfDocument(raw) as doc:
        total = len(doc)
        if start_page > total:
            raise AppError("invalid_page_range", "起始页超过 PDF 总页数")
        for idx in range(start_page - 1, min(end_page, total)):
            page = doc[idx]
            tp = page.get_textpage()
            try:
                text = tp.get_text_range()[:20000]
            finally:
                tp.close()
            scale = min(2.0, 1600.0 / max(page.get_size()))
            bitmap = page.render(scale=scale)
            buf = BytesIO()
            bitmap.to_pil().save(buf, format="PNG")
            bitmap.close()
            page.close()
            pages.append(
                {
                    "page": idx + 1,
                    "total_pages": total,
                    "text": text.strip(),
                    "image_data_url": image_to_data_url(buf.getvalue()),
                }
            )
    return pages


def parse(filename: str, content: bytes, limit: int) -> tuple[str, str, str | None, str, int | None]:
    kind = KINDS.get(Path(filename).suffix.lower())
    if not kind:
        raise AppError("unsupported_file", "不支持的文件类型")
    digest = hashlib.sha256(content).hexdigest()
    text: str | None = None
    page_count: int | None = None
    content_type = MIMES.get(kind, "application/octet-stream")

    try:
        if kind in {"text", "html"}:
            text = content.decode("utf-8-sig")
            if kind == "html":
                parser = TextParser()
                parser.feed(text)
                text = "".join(parser.parts)
        elif kind == "pdf":
            import pdfplumber

            parts = []
            with pdfplumber.open(BytesIO(content)) as document:
                page_count = len(document.pages)
                if page_count > 120:
                    raise AppError("too_many_pages", "PDF 最多支持 120 页")
                total = 0
                for page in document.pages:
                    value = page.extract_text() or ""
                    total += len(value)
                    if total > limit:
                        raise AppError("input_too_long", f"解析文字超过 {limit} 字符")
                    parts.append(value)
            # 扫描件 PDF 允许 extracted_text 为空，后续由视觉模型按页渲染解析
            text = "\n".join(parts).strip() or None
        elif kind == "docx":
            from docx import Document

            with ZipFile(BytesIO(content)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 40 * 1024 * 1024:
                    raise AppError("expanded_file_too_large", "文档解压大小超过 40 MB")
            document = Document(BytesIO(content))
            parts = [p.text for p in document.paragraphs if p.text.strip()]
            parts += [
                "\t".join(cell.text.strip() for cell in row.cells)
                for table in document.tables
                for row in table.rows
            ]
            text = "\n".join(parts)
        elif kind == "xlsx":
            import openpyxl

            with ZipFile(BytesIO(content)) as archive:
                if sum(item.file_size for item in archive.infolist()) > 40 * 1024 * 1024:
                    raise AppError("expanded_file_too_large", "表格解压大小超过 40 MB")
            wb = openpyxl.load_workbook(BytesIO(content), read_only=True, data_only=False)
            try:
                page_count = len(wb.sheetnames)
                lines: list[str] = []
                total = 0
                for sheet_name in wb.sheetnames[:20]:
                    ws = wb[sheet_name]
                    lines.append(f"## 工作表：{sheet_name}")
                    for r_idx, row in enumerate(ws.iter_rows(max_row=1000, max_col=50, values_only=True)):
                        if r_idx >= 1000:
                            break
                        vals = [("" if cell is None else str(cell)) for cell in row]
                        if any(v.strip() for v in vals):
                            line = "\t".join(vals)
                            total += len(line)
                            if total > limit:
                                raise AppError("input_too_long", f"解析表格文字超过 {limit} 字符")
                            lines.append(line)
                text = "\n".join(lines)
            finally:
                wb.close()
        else:
            with Image.open(BytesIO(content)) as image:
                if image.format not in {"PNG", "JPEG", "WEBP"} or image.width * image.height > 25_000_000:
                    raise AppError("invalid_image", "图片格式不支持或像素超过 2500 万")
                content_type = Image.MIME[image.format]
                image.verify()
    except AppError:
        raise
    except Exception:
        raise AppError("file_parse_failed", "文件无法解析，请检查格式、UTF-8 编码或是否加密") from None

    if text is not None:
        text = text.strip()
        if not text and kind != "pdf":
            raise AppError("empty_document", "文档未包含可提取文字")
        if len(text) > limit:
            raise AppError("input_too_long", f"解析文字超过 {limit} 字符")

    return kind, content_type, text, digest, page_count


def public_file(row) -> dict:
    return {
        "id": row.id,
        "filename": row.filename,
        "kind": row.kind,
        "content_type": row.content_type,
        "sha256": row.sha256,
        "size_bytes": row.size_bytes,
        "page_count": row.page_count,
        "has_text": bool(row.extracted_text),
        "created_at": row.created_at,
    }
