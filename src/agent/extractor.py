"""基于 AI 的摘要与关键信息提取。"""
import json
import logging
from typing import Any, Optional

from src.doc_loader.types import ParsedDocument

logger = logging.getLogger(__name__)

DEFAULT_SYSTEM = """你是一个学习笔记助手。根据用户提供的文档内容，提取并输出结构化信息，用于生成 Markdown 学习笔记。
请用 JSON 格式回复，且只输出 JSON，不要其他说明。格式如下：
{
  "summary": "一段简短摘要（2-5句话）",
  "points": ["要点1", "要点2", "要点3", ...],
  "keywords": ["关键词1", "关键词2", ...]
}
要求：要点清晰、可读性强；关键词有助于后续检索。"""


def _call_openai_compatible(
    api_key: str,
    base_url: str,
    model: str,
    max_tokens: int,
    system: str,
    user_content: str,
) -> str:
    """调用 OpenAI 兼容 API。"""
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("请安装 openai: pip install openai")

    client = OpenAI(api_key=api_key, base_url=base_url.rstrip("/"))
    resp = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user_content},
        ],
    )
    text = (resp.choices[0].message.content or "").strip()
    return text


def extract_summary(
    doc: ParsedDocument,
    api_key: str,
    base_url: str,
    model: str,
    max_tokens: int = 4096,
    max_content_chars: int = 12000,
) -> dict[str, Any]:
    """
    对解析后的文档做摘要与要点提取，返回 summary / points / keywords。
    """
    content = doc.get_effective_content(max_chars=max_content_chars)
    if not content:
        return {"summary": "", "points": [], "keywords": []}

    user_content = f"# {doc.title}\n\n来源：{doc.source_type.value}\n\n正文：\n\n{content}"

    try:
        raw = _call_openai_compatible(
            api_key=api_key,
            base_url=base_url,
            model=model,
            max_tokens=max_tokens,
            system=DEFAULT_SYSTEM,
            user_content=user_content,
        )
        # 尝试解析 JSON（可能被 markdown 代码块包裹）
        raw = raw.strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        data = json.loads(raw)
        summary = data.get("summary", "")
        points = data.get("points") or []
        keywords = data.get("keywords") or []
        if isinstance(points, str):
            points = [points]
        if isinstance(keywords, str):
            keywords = [keywords]
        logger.info("AI 提取完成: summary=%d字, points=%d", len(summary), len(points))
        return {"summary": summary, "points": points, "keywords": keywords}
    except Exception as e:
        logger.exception("AI 提取失败: %s", e)
        return {
            "summary": content[:500] + "..." if len(content) > 500 else content,
            "points": [],
            "keywords": [],
        }
