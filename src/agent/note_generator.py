"""生成 Markdown 学习笔记。"""
from datetime import datetime
from typing import Any

from src.doc_loader.types import ParsedDocument


def _escape_md(s: str) -> str:
    """避免破坏 Markdown 的字符。"""
    return s.replace("\\", "\\\\").replace("`", "\\`")


def build_note_md(
    doc: ParsedDocument,
    extracted: dict[str, Any],
    style: str = "default",
) -> str:
    """
    根据解析文档与提取结果生成 Markdown 笔记。
    :param doc: 解析后的文档
    :param extracted: extract_summary 返回的 summary/points/keywords
    :param style: 可选 "default" | "简洁" | "详细"
    """
    lines: list[str] = []
    title = doc.title or "未命名文档"
    source_label = doc.source_type.value
    source_url = doc.url or (str(doc.file_path) if doc.file_path else "")
    now = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Frontmatter / 元数据
    lines.append("---")
    lines.append(f"title: {title}")
    lines.append(f"source: {source_label}")
    if source_url:
        lines.append(f"url: {source_url}")
    lines.append(f"created: {now}")
    lines.append("---")
    lines.append("")

    # 标题与来源
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"- **来源**：{source_label}")
    if source_url:
        lines.append(f"- **链接/路径**：{source_url}")
    lines.append(f"- **生成时间**：{now}")
    lines.append("")

    summary = extracted.get("summary", "")
    points = extracted.get("points", [])
    keywords = extracted.get("keywords", [])

    if summary:
        lines.append("## 摘要")
        lines.append("")
        lines.append(summary)
        lines.append("")

    if points:
        lines.append("## 要点")
        lines.append("")
        for i, p in enumerate(points, 1):
            if isinstance(p, str):
                lines.append(f"{i}. {p}")
            else:
                lines.append(f"{i}. {p}")
        lines.append("")

    if keywords and style != "简洁":
        lines.append("## 关键词")
        lines.append("")
        lines.append(" ".join(f"`{k}`" for k in keywords[:20]))
        lines.append("")

    return "\n".join(lines)
