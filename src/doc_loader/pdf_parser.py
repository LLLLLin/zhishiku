"""PDF 解析：提取文本与基础结构（标题、段落）。"""
import logging
from pathlib import Path
from typing import Optional

from .types import ParsedDocument, SourceType

logger = logging.getLogger(__name__)


def parse_pdf(path: Path | str, max_chars: Optional[int] = None) -> ParsedDocument:
    """
    解析 PDF，提取文本与段落。
    :param path: PDF 文件路径
    :param max_chars: 最大字符数限制，超出则截断
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"PDF 不存在: {path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"非 PDF 文件: {path}")

    try:
        import fitz  # PyMuPDF
    except ImportError:
        raise ImportError("请安装 PyMuPDF: pip install PyMuPDF")

    doc = fitz.open(path)
    title = path.stem
    segments: list[str] = []
    full_text: list[str] = []

    try:
        for page in doc:
            blocks = page.get_text("dict").get("blocks", [])
            for block in blocks:
                if "lines" not in block:
                    continue
                for line in block["lines"]:
                    for span in line.get("spans", []):
                        t = (span.get("text") or "").strip()
                        if t:
                            full_text.append(t)
                            segments.append(t)
    finally:
        doc.close()

    content = "\n\n".join(full_text)
    if max_chars and len(content) > max_chars:
        content = content[:max_chars] + "\n\n[... 内容已截断 ...]"

    logger.info("PDF 解析完成: %s, 约 %d 字", path.name, len(content))
    return ParsedDocument(
        source_type=SourceType.PDF,
        title=title,
        file_path=path,
        content=content,
        segments=segments,
    )
