"""飞书事件解析：URL 校验、接收消息事件。"""
import json
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)


def is_url_verification(body: dict[str, Any]) -> bool:
    """是否为事件订阅 URL 校验请求。"""
    return body.get("type") == "url_verification"


def get_challenge(body: dict[str, Any]) -> Optional[str]:
    """获取校验 challenge，用于响应飞书。"""
    return body.get("challenge")


def parse_event(body: dict[str, Any]) -> tuple[Optional[str], Optional[dict]]:
    """
    解析事件回调 body。
    :return: (event_type, event_payload)，非事件则 (None, None)
    """
    if is_url_verification(body):
        return "url_verification", body

    schema = body.get("schema")
    if schema != "2.0":
        return None, None

    header = body.get("header") or {}
    event_type = header.get("event_type")
    event = body.get("event") or {}
    return event_type, {"header": header, "event": event}


def get_message_from_event(event_type: str, payload: dict) -> Optional[dict]:
    """
    从 im.message.receive_v1 中提取消息信息。
    :return: {"chat_id", "message_id", "chat_type", "content_text", "message_type"} 或 None
    """
    if event_type != "im.message.receive_v1":
        return None
    event = payload.get("event") or {}
    message = event.get("message") or {}
    chat_id = message.get("chat_id")
    message_id = message.get("message_id")
    chat_type = message.get("chat_type", "p2p")
    message_type = message.get("message_type", "")
    content = message.get("content") or "{}"
    try:
        content_obj = json.loads(content) if isinstance(content, str) else content
        content_text = (content_obj.get("text") or "").strip()
    except Exception:
        content_text = ""
    if not chat_id or not message_id:
        return None
    return {
        "chat_id": chat_id,
        "message_id": message_id,
        "chat_type": chat_type,
        "content_text": content_text,
        "message_type": message_type,
    }
