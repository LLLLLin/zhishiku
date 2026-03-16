"""飞书指令解析：识别链接/总结/帮助，并调用 pipeline 生成笔记。"""
import logging
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

HELP_TEXT = """📖 **知识库助手** 使用说明

• 发送一个 **网页链接**：我会抓取正文并生成学习笔记，保存到本地。
• 发送 **「总结」+ 链接** 或 **「笔记」+ 链接**：同上。
• 发送 **帮助** / **help**：显示本说明。

注意：仅支持文本消息；链接需为 http(s) 开头。PDF 等文件后续支持。"""


def _is_url(s: str) -> bool:
    s = s.strip()
    return s.startswith("http://") or s.startswith("https://")


def _extract_url(text: str) -> Optional[str]:
    """从文本中提取第一个 URL。"""
    text = text.strip()
    if _is_url(text):
        return text.split()[0].strip()
    # 常见指令前缀
    for prefix in ("总结", "笔记", "保存", "解析"):
        if text.startswith(prefix):
            rest = text[len(prefix):].strip()
            if rest:
                return rest.split()[0].strip() if _is_url(rest) else None
    # 任意位置 URL
    m = re.search(r"https?://[^\s]+", text)
    return m.group(0).strip() if m else None


def _normalize_user_input(raw: str) -> str:
    """去掉 @提及、首尾空白和常见括号，便于匹配指令。"""
    if not raw:
        return ""
    s = raw.strip()
    # 去掉开头的 @提及（如 @笔记助手 或 @机器人名），支持中文名
    s = re.sub(r"^@\S+\s*", "", s).strip()
    # 再去掉可能存在的 @名字 在中间前有空格的情况
    s = re.sub(r"^@[^\s]+", "", s).strip()
    # 去掉首尾全角括号、引号等
    s = re.sub(r"^[「『\"\s]+|[」』\"\s]+$", "", s).strip()
    return s


def handle_command(
    content_text: str,
    notes_root: Optional[Path] = None,
) -> tuple[str, Optional[Path]]:
    """
    根据用户输入执行对应逻辑。
    :param content_text: 用户发送的文本
    :param notes_root: 笔记根目录，None 则用配置
    :return: (要回复的文本, 若生成了笔记则为笔记路径否则 None)
    """
    raw = content_text or ""
    text = _normalize_user_input(raw)
    if not text:
        return "请发送一条文本（链接或指令）。", None

    low = text.lower().strip()
    # 帮助：支持 "帮助"、"help"、"「帮助」"、"?", "？" 等
    if low in ("帮助", "help", "？", "?", "「帮助」", "「help」"):
        return HELP_TEXT, None
    if low.replace("「", "").replace("」", "").strip() in ("帮助", "help"):
        return HELP_TEXT, None

    url = _extract_url(text)
    if not url:
        return "未识别到有效链接。请发送一个 http(s) 开头的网页链接，或发送「帮助」查看说明。", None

    try:
        from config.settings import Settings
        from src.pipeline.run import run_from_url, get_note_preview
        from src.storage.note_store import get_relative_path

        settings = Settings()
        notes_root = notes_root or settings.ensure_notes_dir()
        doc, path = run_from_url(
            url,
            notes_root=notes_root,
            subdir="网页",
        )
        rel = get_relative_path(path, notes_root)
        preview = get_note_preview(path.read_text(encoding="utf-8"), max_chars=150)
        reply = f"✅ 已生成学习笔记\n\n**标题**：{doc.title}\n**保存位置**：`{rel}`\n**摘要预览**：{preview}"
        return reply, path
    except FileNotFoundError as e:
        logger.warning("笔记生成失败(文件): %s", e)
        return "处理失败：未找到或无法读取该资源。", None
    except Exception as e:
        logger.exception("笔记生成失败: %s", e)
        return f"处理失败：{str(e)[:200]}", None
