# AI Agent 知识库助手

通过 QQ 机器人 / 飞书机器人接收链接或指令，自动抓取网页或 PDF、提取核心信息并生成 Markdown 学习笔记，保存到本地「笔记」目录。

## 飞书对接

### 1. 配置

在项目根目录复制 `.env.example` 为 `.env`，填写：

```bash
# 飞书应用（开放平台创建应用后获取）
FEISHU_APP_ID=cli_xxxxx
FEISHU_APP_SECRET=xxxxx

# AI 与笔记（必填，用于生成笔记）
OPENAI_API_KEY=sk-xxx
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini
```

### 2. 飞书开放平台

1. 在 [飞书开放平台](https://open.feishu.cn/) 创建企业自建应用。
2. **开启机器人能力**：在应用「功能」→「机器人」中启用机器人。
3. 在「权限管理」→「接口权限」→「消息与群组」中开通以下权限（名称以开发者后台为准）：

   **接收消息**（订阅 `im.message.receive_v1` 需至少其一）：
   - **获取用户发给机器人的单聊消息**（私聊必开）
   - 或：读取用户发给机器人的单聊消息（历史权限）
   - 若需群聊：**获取用户在群组中 @ 机器人的消息**，或「获取群组中所有消息」

   **发送消息**：
   - **获取与发送单聊、群组消息**（新版权限名）
   - 或历史版：**以应用的身份发消息**

   > 部分权限需企业管理员审核，通过后生效。
5. 在「事件订阅」中：
   - 请求 URL 配置为：`https://你的公网域名/webhook/feishu`
   - 订阅事件勾选：`im.message.receive_v1`（接收消息）
   - 保存后飞书会向该 URL 发送校验请求，服务需已启动并返回 `challenge`。

### 3. 启动服务

**未暴露公网时（推荐）**：用长连接，无需配置回调 URL：

```bash
cd 知识库
.venv/bin/pip install -r requirements.txt   # 含 lark-oapi
.venv/bin/python run_feishu_ws.py
```

飞书后台「事件订阅」选择 **「通过长连接接收事件」**，勾选「接收消息 v2.0」，无需填请求 URL。

**已有一台公网服务器时**：用回调方式，启动 `run_feishu.py`，默认监听 `0.0.0.0:8765`，在飞书填 `https://你的域名/webhook/feishu`。本地调试可用 ngrok 暴露 8765 再填 ngrok 的 HTTPS 地址。

### 4. 使用

- 在飞书中与机器人私聊，或拉入群并 @ 机器人。
- 发送 **「帮助」** 或 **「help」**：机器人会回复使用说明（可用来确认 Bot 是否在工作）。
- 发送一条 **网页链接**（如 `https://example.com/article`）：机器人会抓取正文、调用 AI 生成笔记并保存到项目下 `笔记/网页/`，并回复摘要与保存路径。

**如何确认服务在跑**：浏览器或 `curl http://127.0.0.1:8765/health`，若返回 `{"status":"ok","service":"feishu-bot"}` 即表示本机服务正常。详细使用与自检见 [docs/飞书Bot使用说明.md](docs/飞书Bot使用说明.md)。

## 本地使用（不通过机器人）

```python
from src.pipeline.run import run_from_url, run_from_pdf

# 从 URL 生成笔记
doc, path = run_from_url("https://example.com/article")
print("笔记已保存:", path)

# 从本地 PDF 生成笔记
doc, path = run_from_pdf("/path/to/file.pdf")
```

## 项目结构

- `config/settings.py`：配置（环境变量 / .env）
- `src/doc_loader/`：PDF、网页解析
- `src/agent/`：AI 摘要与笔记生成
- `src/storage/`：笔记写入「笔记」目录
- `src/pipeline/run.py`：串联流程
- `src/feishu/`：飞书鉴权、事件解析、指令处理、HTTP 回调服务
