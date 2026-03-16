#!/usr/bin/env python3
"""
飞书机器人 - 长连接模式（无需公网、无需配置回调 URL）。
本机主动连接飞书 WebSocket，接收消息并回复，类似 Clawbot。
使用前在飞书开放平台：开启机器人、订阅「接收消息」事件、选择「长连接」方式即可。
"""
import json
import logging
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def _get_message_info(data) -> dict | None:
    """从 P2ImMessageReceiveV1 事件中提取 chat_id, message_id, chat_type, content_text, message_type。"""
    try:
        # 支持 SDK 对象或 dict
        if isinstance(data, dict):
            event = data.get("event") or data
            msg = event.get("message") if isinstance(event, dict) else None
        else:
            event = data.event if hasattr(data, "event") else data
            msg = getattr(event, "message", None) if event else None
        if isinstance(event, dict):
            msg = msg or event.get("message")
        if not msg:
            return None
        if isinstance(msg, dict):
            chat_id = msg.get("chat_id")
            message_id = msg.get("message_id")
            chat_type = msg.get("chat_type") or "p2p"
            message_type = msg.get("message_type") or "text"
            content = msg.get("content") or ""
        else:
            chat_id = getattr(msg, "chat_id", None)
            message_id = getattr(msg, "message_id", None)
            chat_type = getattr(msg, "chat_type", None) or "p2p"
            message_type = getattr(msg, "message_type", None) or "text"
            content = getattr(msg, "content", None) or ""
        if isinstance(content, str):
            try:
                obj = json.loads(content)
                content_text = (obj.get("text") or "").strip()
            except Exception:
                content_text = ""
        else:
            content_text = (content.get("text") if isinstance(content, dict) else "") or ""
        if not chat_id or not message_id:
            return None
        return {
            "chat_id": chat_id,
            "message_id": message_id,
            "chat_type": chat_type,
            "content_text": content_text,
            "message_type": message_type,
        }
    except Exception as e:
        logger.exception("解析消息事件失败: %s", e)
        return None


def main():
    from config.settings import Settings
    from src.feishu.client import FeishuClient
    from src.feishu.commands import handle_command

    settings = Settings()
    app_id = settings.feishu_app_id
    app_secret = settings.feishu_app_secret
    if not app_id or not app_secret:
        raise ValueError("请配置 .env 中的 FEISHU_APP_ID 与 FEISHU_APP_SECRET")

    try:
        import lark_oapi as lark
    except ImportError:
        raise ImportError("请安装飞书 SDK: pip install lark-oapi")

    client = FeishuClient(app_id, app_secret)

    def do_p2_im_message_receive_v1(data):
        msg_info = _get_message_info(data)
        if not msg_info:
            return
        if msg_info.get("message_type") != "text":
            reply = "请发送文本消息（链接或「帮助」）。"
        else:
            reply, _ = handle_command(msg_info.get("content_text") or "")
        chat_id = msg_info["chat_id"]
        message_id = msg_info["message_id"]
        chat_type = msg_info.get("chat_type") or "p2p"
        if chat_type == "p2p":
            client.send_text(chat_id, reply, receive_id_type="chat_id")
        else:
            client.reply_text(message_id, reply)

    event_handler = (
        lark.EventDispatcherHandler.builder("", "")
        .register_p2_im_message_receive_v1(do_p2_im_message_receive_v1)
        .build()
    )

    logger.info("飞书长连接模式启动中（无需公网 / 无需配置回调 URL）…")
    ws_cli = lark.ws.Client(
        app_id,
        app_secret,
        event_handler=event_handler,
        log_level=lark.LogLevel.INFO,
    )
    ws_cli.start()


if __name__ == "__main__":
    main()
