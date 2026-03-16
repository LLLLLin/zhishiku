"""
飞书事件回调 HTTP 服务。
需在飞书开发者后台配置「事件订阅」请求 URL 为本服务暴露的地址，如 https://your-domain/webhook/feishu。
"""
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from .client import FeishuClient
from .events import get_challenge, get_message_from_event, is_url_verification, parse_event
from .commands import handle_command

logger = logging.getLogger(__name__)
_executor = ThreadPoolExecutor(max_workers=4)


def _process_message_and_reply(
    app_id: str,
    app_secret: str,
    chat_id: str,
    message_id: str,
    chat_type: str,
    content_text: str,
) -> None:
    """后台：处理用户消息并回复。"""
    try:
        reply_text, _ = handle_command(content_text)
        client = FeishuClient(app_id, app_secret)
        if chat_type == "p2p":
            client.send_text(chat_id, reply_text, receive_id_type="chat_id")
        else:
            client.reply_text(message_id, reply_text)
    except Exception as e:
        logger.exception("飞书消息处理异常: %s", e)


def create_feishu_app(app_id: str, app_secret: str):
    """创建 FastAPI 应用，用于飞书事件回调。"""
    try:
        from fastapi import FastAPI, Request, Response
        from fastapi.responses import JSONResponse
    except ImportError:
        raise ImportError("请安装 fastapi: pip install fastapi uvicorn")

    app = FastAPI(title="Feishu Bot Webhook")

    @app.get("/health")
    async def health():
        """健康检查：用于确认服务是否在运行。"""
        return {"status": "ok", "service": "feishu-bot"}

    @app.post("/webhook/feishu")
    async def webhook(request: Request):
        body = await request.json()
        # URL 校验
        if is_url_verification(body):
            challenge = get_challenge(body)
            if challenge:
                return JSONResponse(content={"challenge": challenge})
            return Response(status_code=200)

        event_type, payload = parse_event(body)
        if not event_type or not payload:
            return Response(status_code=200)

        if event_type == "im.message.receive_v1":
            msg_info = get_message_from_event(event_type, payload)
            if not msg_info:
                return Response(status_code=200)
            if msg_info.get("message_type") != "text":
                client = FeishuClient(app_id, app_secret)
                chat_id = msg_info["chat_id"]
                message_id = msg_info["message_id"]
                ct = msg_info["chat_type"]
                if ct == "p2p":
                    client.send_text(chat_id, "请发送文本消息（链接或「帮助」）。", receive_id_type="chat_id")
                else:
                    client.reply_text(message_id, "请发送文本消息（链接或「帮助」）。")
                return Response(status_code=200)

            # 先立即返回 200，再异步处理（避免飞书 3 秒超时）
            content_text = msg_info.get("content_text") or ""
            _executor.submit(
                _process_message_and_reply,
                app_id,
                app_secret,
                msg_info["chat_id"],
                msg_info["message_id"],
                msg_info["chat_type"],
                content_text,
            )
        return Response(status_code=200)

    return app


def run_feishu_server(host: str = "0.0.0.0", port: int = 8765):
    """启动飞书回调 HTTP 服务。"""
    from config.settings import Settings
    settings = Settings()
    app_id = settings.feishu_app_id
    app_secret = settings.feishu_app_secret
    if not app_id or not app_secret:
        raise ValueError("请配置 FEISHU_APP_ID 与 FEISHU_APP_SECRET")
    app = create_feishu_app(app_id, app_secret)
    try:
        import uvicorn
        uvicorn.run(app, host=host, port=port)
    except ImportError:
        raise ImportError("请安装 uvicorn: pip install uvicorn")
