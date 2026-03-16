"""网页解析：请求 URL、提取正文、过滤噪音。"""
import logging
import re
from typing import Optional
from urllib.parse import urlparse

import httpx
from readability import Document

from .types import ParsedDocument, SourceType

logger = logging.getLogger(__name__)

USER_AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"


def _strip_html(html: str) -> str:
    """简单去除 HTML 标签并还原换行。"""
    text = re.sub(r"<br\s*/?>", "\n", html, flags=re.I)
    text = re.sub(r"</p>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return text


def _normalize_text(s: str) -> str:
    """合并空白、去掉多余空行。"""
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"\n\s*\n", "\n\n", s)


def parse_url(url: str, max_chars: Optional[int] = None, timeout: float = 15.0) -> ParsedDocument:
    """
    抓取 URL 并提取正文。
    :param url: 网页地址
    :param max_chars: 最大字符数
    :param timeout: 请求超时秒数
    """
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    with httpx.Client(timeout=timeout, follow_redirects=True) as client:
        resp = client.get(url, headers={"User-Agent": USER_AGENT})
        resp.raise_for_status()
        html = resp.text

    doc = Document(html)
    title = _normalize_text(doc.title() or "")
    raw_summary = doc.summary() or ""
    content = _normalize_text(_strip_html(raw_summary))

    if not content or len(content) < 50:
        logger.warning("网页正文过短或无法提取: %s", url)
        content = "(无法提取有效正文，请检查链接或页面结构)"

    if max_chars and len(content) > max_chars:
        content = content[:max_chars] + "\n\n[... 内容已截断 ...]"

    # 按段落分段
    segments = [p.strip() for p in content.split("\n\n") if p.strip()]

    logger.info("网页解析完成: %s, 约 %d 字", urlparse(url).netloc, len(content))
    return ParsedDocument(
        source_type=SourceType.WEB,
        title=title or urlparse(url).path or "未命名",
        url=url,
        content=content,
        segments=segments,
    )
