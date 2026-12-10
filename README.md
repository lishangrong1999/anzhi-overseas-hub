# 安之 AI 海外社媒工作台

> 专注于海外五大主流社媒平台的本地多账号监控、采集、热榜趋势、AI 文案拆解与运营工作台。  
> 所有账号登录态、代理配置、数据库与下载素材全部保存在本机，安全隔离、开箱即用。

---

## 核心能力

### 1. 五大海外平台支持
| 平台 | 核心能力 |
|---|---|
| **TikTok** | 21 大垂类实时热榜、关键词视频采集、主页作品/评论监控、无水印下载、视频自动发布、用户互动 |
| **Instagram** | 热门 `#hashtag` 趋势榜、关键词/话题采集、主页与评论监控、轮播与 Reels 下载、发布、Direct 私信 |
| **Twitter (X)** | 关键词推文采集、主页与回复监控、高清视频与原图下载、发推/串推/互动、私信 |
| **Facebook** | 关键词采集、个人/公共主页/群组作品与评论监控、媒体下载、多目标发布、Messenger 私信 |
| **YouTube** | 关键词筛选采集、频道视频与 Shorts/评论监控、`yt-dlp` 高清下载、Studio 上传、互动与养号 |

### 2. 工作台主要模块
- **指挥概览**：跨 5 大海外平台账号健康态势、今日采集统计与快捷入口。
- **热榜趋势**：实时拉取 **TikTok 21 垂类热门视频**（带播放/点赞/互动率/高频热词/热门 BGM）、**Instagram 热门话题** 与 **Google 全球 14 国实时热搜**，支持一键下载、盯博主或发起关键词采集。
- **汇总预览库**：统一画廊/表格预览主页监控、关键词采集、自有作品与链接下载素材。
- **文案提取与 AI 拆解**：支持音视频 ASR 转写、字幕兜底，并调用大模型生成爆款拆解、逐字分镜脚本与精校文案。
- **账号矩阵 & 代理隔离**：多账号分组/角色管理、每账号独立持久化 Chrome Profile、指纹浏览器内核绑定与海外代理池。
- **运营与安全**：矩阵错峰群发、自动评论与人工审核、聚合私信、统一任务队列、风控中心、通知推送（**Telegram / Bark / Webhook**）、右下角 **AI 助手浮窗**及可选只读 **MCP 服务**。

---

## 团队伙伴一键安装指南

### 环境要求
- **Python 3.10+**（推荐 Python 3.11 或 3.12；无需安装 Node.js，仓库已内置编译好的前端界面）
- **Google Chrome**（建议本机安装系统 Chrome 以便登录海外账号）
- 可访问海外社媒的网络或海外住宅代理

### macOS / Linux 安装与启动

```bash
# 1. 克隆仓库（或直接点击 GitHub 右上角 Code -> Download ZIP 解压）
git clone https://github.com/lishangrong1999/anzhi-overseas-hub.git
cd anzhi-overseas-hub

# 2. 一键安装依赖并启动（首次会自动创建 .venv、安装依赖和浏览器组件，并生成 config.yaml）
chmod +x start.sh
./start.sh
```

### Windows 安装与启动

1. 安装 [Python 3.11 / 3.12](https://www.python.org/downloads/)（安装时务必勾选 **Add Python to PATH**）。
2. 下载本仓库（`git clone https://github.com/lishangrong1999/anzhi-overseas-hub.git` 或点击 GitHub 页面 **Code → Download ZIP** 解压）。
3. 进入解压后的目录，双击运行 **`start.cmd`**（首次运行自动准备环境并打开浏览器）。

### 访问工作台
- 启动成功后会自动在浏览器打开：**`http://127.0.0.1:8002`**
- 首次使用建议：先在「账号矩阵 → 代理池」配置海外代理，再登录对应的 TikTok / Instagram / X / Facebook / YouTube 账号即可开始监控与热榜拉取。

---

## 常用配置与进阶用法

- **修改端口或运行参数**：编辑首次启动生成的 `config.yaml`（或直接在网页「系统设置 → 采集与运行」可视化修改）。
- **数据存储位置**：所有本机数据均保存在 `./data/`（SQLite 数据库 `./data/anzhi_social_hub.db`、媒体下载 `./data/media/`、账号浏览器目录 `./data/profiles/`），日志保存在 `./logs/`。
- **可选只读 MCP 接入**（供外部 AI Agent 查询账号、任务、指标与已提取文案）：
  ```bash
  pip install -r requirements-mcp.txt
  ANZHI_HUB_URL=http://127.0.0.1:8002 python -m app.agent.mcp_server
  ```
- **二次开发前端**（仅修改 `frontend/` 源码时需要 Node.js 18+）：
  ```bash
  npm ci
  npm run build:ui
  ```

---

## 安全提醒
- 本仓库不包含任何个人账号 Cookie、代理密码、API Key 或本地数据库。
- 团队内部分享或备份时，**请勿打包上传 `data/`、`logs/` 和 `config.yaml`**，以免泄露本机登录态与密钥。
