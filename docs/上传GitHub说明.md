# 上传到 GitHub（LLLLLin 账号）

## 已完成的步骤

- 已执行 `git init`，并完成首次提交。
- `.env` 已在 `.gitignore` 中，**不会被提交**（敏感信息安全）。

## 你需要做的

### 1. 在 GitHub 上新建仓库

1. 打开：<https://github.com/new>
2. 使用账号 **LLLLLin** 登录（若未登录请先登录）。
3. **Repository name** 任选其一：
   - `zhishiku`（推荐，与「知识库」对应）
   - 或 `knowledge-base`
4. 选择 **Public**，不要勾选 “Add a README” / “Add .gitignore”（本地已有）。
5. 点击 **Create repository**。

### 2. 在本地添加远程并推送

在项目根目录（`知识库`）下执行（把 `REPO_NAME` 换成你在上一步填的仓库名，例如 `zhishiku`）：

```bash
cd "/Applications/sourcecode/知识库"
git remote add origin https://github.com/LLLLLin/REPO_NAME.git
git branch -M main
git push -u origin main
```

若你建的仓库名是 **zhishiku**，则直接执行：

```bash
git remote add origin https://github.com/LLLLLin/zhishiku.git
git branch -M main
git push -u origin main
```

按提示完成登录/授权后，代码会推送到 GitHub。

### 3. 确认 .env 未上传

推送完成后，在 GitHub 仓库页确认**没有** `.env` 文件；只有 `.env.example` 是正常的。
