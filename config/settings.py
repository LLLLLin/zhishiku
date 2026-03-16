"""配置管理：从环境变量与 .env 读取，敏感信息不入代码。"""
from pathlib import Path
from typing import NamedTuple

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


class AIConfig(NamedTuple):
    """AI 调用配置：api_key, base_url, model, max_tokens。"""
    api_key: str
    base_url: str
    model: str
    max_tokens: int


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_project_root() / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # 笔记存储
    notes_dir: Path = Field(default_factory=lambda: _project_root() / "笔记", description="笔记输出根目录")

    # AI 大模型（OpenAI 兼容）- 默认/备用
    openai_api_key: str = Field(default="", description="OpenAI 或兼容 API Key")
    openai_base_url: str = Field(default="https://api.openai.com/v1", description="API Base URL")
    openai_model: str = Field(default="gpt-4o-mini", description="模型名")
    openai_max_tokens: int = Field(default=4096, ge=512, le=32000, description="单次生成最大 token")

    # DeepSeek（可选，配置后优先使用）
    deepseek_api_key: str = Field(default="", description="DeepSeek API Key")
    deepseek_base_url: str = Field(default="https://api.deepseek.com/v1", description="DeepSeek API Base URL")
    deepseek_model: str = Field(default="deepseek-chat", description="DeepSeek 模型名")
    deepseek_max_tokens: int = Field(default=4096, ge=512, le=32000, description="DeepSeek 单次最大 token")

    # QQ 机器人（可选）
    qq_app_id: str = Field(default="", description="QQ 机器人 AppID")
    qq_token: str = Field(default="", description="QQ 机器人 Token")
    qq_secret: str = Field(default="", description="QQ 机器人 AppSecret")
    qq_sandbox: bool = Field(default=True, description="是否使用沙箱环境")

    # 飞书机器人（可选）
    feishu_app_id: str = Field(default="", description="飞书应用 App ID")
    feishu_app_secret: str = Field(default="", description="飞书应用 App Secret")
    feishu_encrypt_key: str = Field(default="", description="飞书事件加密 Key（可选）")
    feishu_verification_token: str = Field(default="", description="飞书事件校验 Token（可选）")

    # 限流与安全
    max_content_length: int = Field(default=2 * 1024 * 1024, description="单次解析内容最大字节")
    daily_note_limit: int = Field(default=50, ge=1, le=1000, description="每日生成笔记上限（可选）")

    def ensure_notes_dir(self) -> Path:
        """确保笔记目录存在并可写。"""
        p = self.notes_dir
        p.mkdir(parents=True, exist_ok=True)
        return p

    def get_ai_config(self) -> AIConfig:
        """获取当前使用的 AI 配置：若配置了 DeepSeek 则优先用 DeepSeek，否则用 OpenAI。"""
        if self.deepseek_api_key:
            return AIConfig(
                api_key=self.deepseek_api_key,
                base_url=(self.deepseek_base_url or "https://api.deepseek.com/v1").rstrip("/"),
                model=self.deepseek_model or "deepseek-chat",
                max_tokens=self.deepseek_max_tokens,
            )
        return AIConfig(
            api_key=self.openai_api_key,
            base_url=(self.openai_base_url or "https://api.openai.com/v1").rstrip("/"),
            model=self.openai_model or "gpt-4o-mini",
            max_tokens=self.openai_max_tokens,
        )
