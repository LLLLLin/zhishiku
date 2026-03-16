"""
串联流程：URL/文件 → 解析 → AI 提取 → 笔记生成 → 存储。
供本地 CLI 与 QQ/飞书 Bot 共用。
"""
import logging
from pathlib import Path
from typing import Optional

from src.agent.extractor import extract_summary
from src.agent.note_generator import build_note_md
from src.doc_loader import ParsedDocument, parse_pdf, parse_url
from src.storage.note_store import save_note, get_relative_path

logger = logging.getLogger(__name__)


def _get_settings():
    from config.settings import Settings
    return Settings()


def run_from_url(
    url: str,
    notes_root: Optional[Path] = None,
    subdir: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    max_tokens: Optional[int] = None,
    max_content_chars: int = 12000,
) -> tuple[ParsedDocument, Path]:
    """
    从网页 URL 生成笔记并保存。
    :return: (解析文档, 笔记文件路径)
    """
    settings = _get_settings()
    notes_root = notes_root or settings.ensure_notes_dir()
    ai = settings.get_ai_config()
    api_key = api_key or ai.api_key
    base_url = base_url or ai.base_url
    model = model or ai.model
    max_tokens = max_tokens or ai.max_tokens
    max_len = getattr(settings, "max_content_length", None)
    if max_len:
        max_content_chars = min(max_content_chars, max_len // 2)

    doc = parse_url(url, max_chars=max_content_chars)
    extracted = extract_summary(doc, api_key, base_url, model, max_tokens, max_content_chars)
    md = build_note_md(doc, extracted)
    path = save_note(md, doc, notes_root, subdir=subdir or "网页")
    return doc, path


def run_from_pdf(
    file_path: Path | str,
    notes_root: Optional[Path] = None,
    subdir: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    model: Optional[str] = None,
    max_tokens: Optional[int] = None,
    max_content_chars: int = 12000,
) -> tuple[ParsedDocument, Path]:
    """
    从 PDF 文件生成笔记并保存。
    :return: (解析文档, 笔记文件路径)
    """
    settings = _get_settings()
    notes_root = notes_root or settings.ensure_notes_dir()
    ai = settings.get_ai_config()
    api_key = api_key or ai.api_key
    base_url = base_url or ai.base_url
    model = model or ai.model
    max_tokens = max_tokens or ai.max_tokens
    max_len = getattr(settings, "max_content_length", None)
    if max_len:
        max_content_chars = min(max_content_chars, max_len // 2)

    doc = parse_pdf(file_path, max_chars=max_content_chars)
    extracted = extract_summary(doc, api_key, base_url, model, max_tokens, max_content_chars)
    md = build_note_md(doc, extracted)
    path = save_note(md, doc, notes_root, subdir=subdir or "PDF")
    return doc, path


def run_from_input(
    input_str: str,
    notes_root: Optional[Path] = None,
    subdir: Optional[str] = None,
    **kwargs,
) -> tuple[ParsedDocument, Path]:
    """
    根据输入自动判断是 URL 还是本地 PDF 路径，然后执行对应流程。
    :param input_str: 网页 URL 或本地 PDF 路径
    :return: (解析文档, 笔记文件路径)
    """
    s = input_str.strip()
    if s.startswith(("http://", "https://")):
        return run_from_url(s, notes_root=notes_root, subdir=subdir, **kwargs)
    path = Path(s)
    if path.suffix.lower() == ".pdf":
        return run_from_pdf(path, notes_root=notes_root, subdir=subdir, **kwargs)
    raise ValueError("输入应为网页 URL 或本地 .pdf 文件路径")


def get_note_preview(content_md: str, max_chars: int = 200) -> str:
    """从 Markdown 笔记中取前 N 字作为预览（去 frontmatter 和标题）。"""
    lines = content_md.split("\n")
    in_front = False
    collected = []
    for line in lines:
        if line.strip() == "---":
            in_front = not in_front
            continue
        if in_front:
            continue
        if line.startswith("# "):
            continue
        collected.append(line)
    text = "\n".join(collected).strip()
    text = text.replace("\n", " ").strip()
    if len(text) > max_chars:
        return text[:max_chars] + "…"
    return text or "（无预览）"
