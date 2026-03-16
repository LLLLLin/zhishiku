"""笔记存储：命名、可选子目录、写入。"""
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.doc_loader.types import ParsedDocument, SourceType

logger = logging.getLogger(__name__)


def _sanitize_filename(s: str, max_len: int = 80) -> str:
    """生成安全文件名：去掉非法字符、截断过长。"""
    s = re.sub(r'[<>:"/\\|?*]', "_", s)
    s = s.strip().strip(".") or "未命名"
    if len(s) > max_len:
        s = s[:max_len]
    return s


def save_note(
    content: str,
    doc: ParsedDocument,
    notes_root: Path,
    subdir: Optional[str] = None,
) -> Path:
    """
    将 Markdown 笔记写入笔记目录。
    :param content: 笔记正文（Markdown）
    :param doc: 解析文档（用于命名）
    :param notes_root: 笔记根目录
    :param subdir: 可选子目录，如 "网页"、"PDF"、"2025-03"
    :return: 写入后的文件路径
    """
    notes_root = Path(notes_root)
    notes_root.mkdir(parents=True, exist_ok=True)

    if subdir:
        out_dir = notes_root / _sanitize_filename(subdir)
        out_dir.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = notes_root

    date_str = datetime.now().strftime("%Y-%m-%d")
    title_part = _sanitize_filename(doc.title, max_len=50)
    source_part = doc.source_type.value
    base = f"{date_str}_{title_part}_{source_part}"
    base = re.sub(r"_+", "_", base)
    path = out_dir / f"{base}.md"

    # 重名追加序号
    n = 1
    while path.exists():
        path = out_dir / f"{base}_{n}.md"
        n += 1

    path.write_text(content, encoding="utf-8")
    logger.info("笔记已保存: %s", path)
    return path


def get_relative_path(full_path: Path, notes_root: Path) -> str:
    """返回相对于笔记根目录的路径字符串。"""
    try:
        return str(full_path.relative_to(notes_root))
    except ValueError:
        return str(full_path)
