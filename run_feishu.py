#!/usr/bin/env python3
"""
启动飞书事件回调服务。
在飞书开放平台配置「事件订阅」请求 URL 为: https://你的域名/webhook/feishu
本地调试可用 ngrok 等暴露 8765 端口。
"""
import logging
import sys
from pathlib import Path

# 保证项目根在 path 中
_root = Path(__file__).resolve().parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

if __name__ == "__main__":
    from src.feishu.server import run_feishu_server
    run_feishu_server(host="0.0.0.0", port=8765)
