"""文档解析层统一数据模型：结构化文本，供下游提取与笔记生成使用。"""
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Optional

from pydantic import BaseModel, Field


class SourceType(str, Enum):
    PDF = "pdf"
    WEB = "网页"
    TXT = "txt"
    MD = "md"


class ParsedDocument(BaseModel):
    """解析后的文档：来源类型、标题、URL/路径、解析时间、正文内容。"""

    source_type: SourceType
    title: str = ""
    url: Optional[str] = None
    file_path: Optional[Path] = None
    parsed_at: datetime = Field(default_factory=datetime.now)
    content: str = ""
    segments: list[str] = Field(default_factory=list, description="分段正文，便于长文分块")

    def get_effective_content(self, max_chars: Optional[int] = None) -> str:
        """获取用于摘要的正文，可截断。"""
        text = self.content.strip() or "\n".join(self.segments).strip()
        if max_chars and len(text) > max_chars:
            return text[:max_chars] + "\n\n[... 内容已截断 ...]"
        return text
