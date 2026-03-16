"""飞书 API 客户端：鉴权、发送消息、回复消息。"""
import logging
import time
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

FEISHU_BASE = "https://open.feishu.cn/open-apis"


class FeishuClient:
    """飞书开放平台 API 客户端。"""

    def __init__(self, app_id: str, app_secret: str):
        self.app_id = app_id
        self.app_secret = app_secret
        self._token: Optional[str] = None
        self._token_expire_at: float = 0

    def _ensure_token(self) -> str:
        """获取并缓存 tenant_access_token。"""
        if self._token and time.time() < self._token_expire_at - 60:
            return self._token
        url = f"{FEISHU_BASE}/auth/v3/tenant_access_token/internal"
        with httpx.Client() as client:
            resp = client.post(
                url,
                json={"app_id": self.app_id, "app_secret": self.app_secret},
                headers={"Content-Type": "application/json"},
            )
            resp.raise_for_status()
            data = resp.json()
        if data.get("code") != 0:
            raise RuntimeError(f"飞书鉴权失败: {data}")
        self._token = data["tenant_access_token"]
        self._token_expire_at = time.time() + (data.get("expire", 7200) or 7200)
        logger.info("飞书 tenant_access_token 已刷新")
        return self._token

    def send_text(self, receive_id: str, text: str, receive_id_type: str = "chat_id") -> bool:
        """
        发送文本消息。
        :param receive_id: 接收者 ID（chat_id / open_id / user_id）
        :param text: 文本内容
        :param receive_id_type: chat_id | open_id | user_id
        """
        token = self._ensure_token()
        url = f"{FEISHU_BASE}/im/v1/messages"
        payload = {
            "receive_id": receive_id,
            "msg_type": "text",
            "content": __import__("json").dumps({"text": text}, ensure_ascii=False),
        }
        with httpx.Client() as client:
            resp = client.post(
                f"{url}?receive_id_type={receive_id_type}",
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json; charset=utf-8",
                },
            )
        if resp.status_code != 200:
            logger.warning("飞书发消息失败: %s %s", resp.status_code, resp.text)
            return False
        data = resp.json()
        if data.get("code") != 0:
            logger.warning("飞书发消息 API 错误: %s", data)
            return False
        return True

    def reply_text(self, message_id: str, text: str) -> bool:
        """回复指定消息。"""
        token = self._ensure_token()
        url = f"{FEISHU_BASE}/im/v1/messages/{message_id}/reply"
        payload = {
            "msg_type": "text",
            "content": __import__("json").dumps({"text": text}, ensure_ascii=False),
        }
        with httpx.Client() as client:
            resp = client.post(
                url,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json; charset=utf-8",
                },
            )
        if resp.status_code != 200:
            logger.warning("飞书回复消息失败: %s %s", resp.status_code, resp.text)
            return False
        data = resp.json()
        if data.get("code") != 0:
            logger.warning("飞书回复 API 错误: %s", data)
            return False
        return True
