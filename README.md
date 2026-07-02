# B 站视频爬虫 + 实时可视化监控

<div align="center">

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](backend/requirements.txt)
[![Vue](https://img.shields.io/badge/Vue-3.5-brightgreen.svg)](frontend/package.json)
[![CI](https://github.com/Wonly-sun/bilibili-crawler-visualize/actions/workflows/ci.yml/badge.svg)](.github/workflows/ci.yml)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](.github/PULL_REQUEST_TEMPLATE.md)

本地运行的 **Bilibili 视频数据实时爬取与可视化平台**。
输入 BV 号即可对一个视频做深度实时监控，观看播放量、点赞、投币、收藏、转发、弹幕、评论、在线人数的变化。

[功能](#-功能) · [快速开始](#-快速开始) · [接口文档](#-主要接口) · [Roadmap](ROADMAP.md) · [版本说明](版本说明.md)

</div>

---

## 📸 快速预览

> 实际截图待补。可先看下方功能列表与目录结构脑补。

| 主页（热门瀑布流） | 监控详情（实时折线 + 弹幕 + 词云） |
| :---: | :---: |
| _占位_ | _占位_ |

---

## ✨ 功能

- **🏠 主页**：展示 B 站近期热门视频瀑布流（封面 + 标题 + 播放量 + UP 主），点击卡片直达监控详情
- **📈 监控详情**：
  - 输入 **BV 号** → 一键启动后台监控任务
  - 6 项核心数据卡片（播放 / 点赞 / 投币 / 收藏 / 转发 / 弹幕 / 评论）实时刷新
  - 在线人数独立卡片
  - 多系列折线图展示历史趋势（ECharts 5）
  - 弹幕瀑布流（实时 + 历史 500 条）
  - 评论列表（实时 + 历史 200 条）
  - 弹幕 + 评论合并词云（jieba 分词 + ECharts wordcloud）
- **🔌 实时通道**：WebSocket 推送 + 心跳 + 前端自动重连
- **💾 数据持久化**：SQLite（SQLAlchemy 异步 ORM）+ 本地封面缓存

## 🏗️ 技术栈

**后端**：Python 3.10 · FastAPI · SQLite (SQLAlchemy async) · httpx · jieba · 自研 WBI 签名 · 手写 protobuf 解析

**前端**：Vue 3.5 · Vite 5 · TypeScript 5.6 · Pinia 2 · Vue Router 4 · Element Plus 2.8 · ECharts 5.5 · echarts-wordcloud

## 📁 目录结构

```
BilBil_video_crawl_visualize/
├── backend/                          # Python 后端
│   ├── app/
│   │   ├── main.py                   # FastAPI 入口
│   │   ├── config.py                 # .env 读取
│   │   ├── api/                      # REST + WS 端点（health / popular / video / monitor）
│   │   ├── services/                 # B 站客户端、监控任务、词云、封面下载、protobuf、wbi 签名
│   │   ├── models/                   # SQLAlchemy ORM + Pydantic schema
│   │   ├── core/                     # 广播器、限流、日志
│   │   └── proto/                    # 自研 protobuf schema
│   ├── data/                         # 运行时（已在 .gitignore）：bili.db + covers/*.jpg
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/                         # Vue 前端
│   ├── src/
│   │   ├── views/                    # HomeView / MonitorView / AboutView / NotFoundView
│   │   ├── components/               # StatCards / TrendChart / DanmakuStream / CommentList / WordCloud / VideoInput / PopularCard / HealthBanner
│   │   ├── stores/                   # Pinia monitor store
│   │   ├── composables/              # useWsMonitor（WS 重连）
│   │   ├── api/                      # axios + 类型
│   │   └── utils/                    # format
│   ├── package.json
│   └── vite.config.ts                # proxy: /api, /static, /ws → 8000
│
├── .github/
│   ├── workflows/ci.yml              # 后端 ruff+import smoke / 前端 typecheck+build
│   └── PULL_REQUEST_TEMPLATE.md
├── ROADMAP.md                        # 后续可拓展方向
├── 版本说明.md                       # 详细版本变更日志
├── LICENSE                           # MIT
├── README.md
└── .gitignore
```

## 🚀 快速开始

### 前置要求

- **Python 3.10+**（推荐 3.11）
- **Node.js 20+**（推荐 LTS）
- **Git**

### 1. 克隆仓库

```bash
git clone https://github.com/Wonly-sun/bilibili-crawler-visualize.git
cd bilibili-crawler-visualize
```

### 2. 启动后端

<details>
<summary><b>Windows (PowerShell / Git Bash)</b></summary>

```bash
cd backend
python -m venv ../.venv
../.venv/Scripts/python.exe -m pip install -r requirements.txt
../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
</details>

<details>
<summary><b>macOS / Linux</b></summary>

```bash
cd backend
python3 -m venv ../.venv
source ../.venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
</details>

> 首次启动会自动在 `backend/data/` 创建 SQLite 数据库和 `covers/` 目录。

### 3. 启动前端（新开一个终端）

```bash
cd frontend
npm install
npm run dev
# 浏览器打开 http://127.0.0.1:5173
```

> Vite 会把 `/api`、`/static`、`/ws` 反代到 `127.0.0.1:8000`。

### 4. （可选）登录 Cookie

编辑 `backend/.env`（从 `.env.example` 复制一份）：

```bash
cp backend/.env.example backend/.env   # macOS/Linux
copy backend\.env.example backend\.env # Windows
```

```env
SESSDATA=xxxxxxxxxxxxxxxxxxxxxxxxxxxx
BUVID3=xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

填入后评论接口可以拿到全量数据；不填也能跑，但评论/弹幕会被 B 站风控限流。

### 5. 试一下

打开主页 → 点任意热门卡片 → 在监控页输入 `BV1GJ411X7H7`（已验证可用）→ 点"开始监控"。

## 🔌 主要接口

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| GET | `/api/popular?limit=20` | 热门视频（10 分钟缓存） |
| GET | `/api/video/{bvid}` | 视频元信息（首次会下载封面） |
| GET | `/static/covers/{bvid}.jpg` | 本地封面 |
| POST | `/api/monitor/start` `body:{bvid}` | 启动监控 |
| POST | `/api/monitor/stop`  `body:{bvid}` | 停止监控 |
| GET | `/api/monitor/list` | 当前运行中的监控列表 |
| GET | `/api/monitor/{bvid}/status` | 任务状态 |
| GET | `/api/monitor/{bvid}/snapshots?limit=720` | 时序快照 |
| GET | `/api/monitor/{bvid}/danmaku?page=1&size=100` | 弹幕 |
| GET | `/api/monitor/{bvid}/comments?page=1&size=30&sort=ctime\|like` | 评论 |
| GET | `/api/monitor/{bvid}/wordcloud?top=150&source=both\|danmaku\|comments` | 词频 |
| WS | `/ws/monitor/{bvid}` | 实时推送 |

### WS 消息信封

```jsonc
{
  "type": "snapshot" | "danmaku" | "comment" | "wordcloud" | "health" | "video_removed" | "pong" | "hello",
  "ts": 1700000000000,
  "payload": { /* 类型相关 */ }
}
```

## ⏱ 轮询节奏（默认，可在 `.env` 调整）

| 指标 | 间隔 |
|---|---|
| 统计（播放 / 点赞 / …） | 10 s |
| 在线人数 | 15 s |
| 弹幕 | 30 s |
| 评论 | 30 s |
| 热门缓存 | 600 s |

## ⚠️ 注意事项

- **只读应用**：不发评论、不下视频本体、不登录用户态。
- **匿名风控**：无 `SESSDATA` 模式下评论接口会被 B 站风控，前端会用降级横幅提示。
- **内存态任务**：后端进程重启后，正在运行的监控任务会丢失（DB 数据保留），需重新 `POST /api/monitor/start`。
- **桌面端**：单机本地演示用，目标桌面 ≥ 1280 px（移动端适配见 [Roadmap](ROADMAP.md)）。

## 🧪 已验证的 BV 号（测试用）

- `BV1GJ411X7H7` — 老视频，6+ 弹幕，少量评论
- 主页热门列表里能点开的视频基本都可用

## ❓ 常见问题

<details>
<summary><b>Q: 启动前端后白屏/接口 404？</b></summary>

A: 大概率后端没起。先确认 `http://127.0.0.1:8000/api/health` 返回 `{"ok": true}`。Vite proxy 在 `frontend/vite.config.ts` 里，需要后端在 8000 端口。
</details>

<details>
<summary><b>Q: 评论/弹幕一直是空的？</b></summary>

A: 匿名调用 B 站 `/reply` 接口会被风控。在 `backend/.env` 里填上你自己的 `SESSDATA` / `BUVID3`（从浏览器 DevTools → Application → Cookies 里复制）。
</details>

<details>
<summary><b>Q: 监控启动后数据不刷新？</b></summary>

A: 打开浏览器 DevTools → Network → WS，看 `/ws/monitor/{bvid}` 是否连上。断开的话右键连接 → "Reconnect"。也可以看后端终端日志里的 `monitor task` 行。
</details>

<details>
<summary><b>Q: 重新 `git pull` 后依赖要重装吗？</b></summary>

A: `requirements.txt` 或 `package.json` 有改动时需要。后端 `pip install -r backend/requirements.txt`，前端 `rm -rf node_modules && npm install`。
</details>

<details>
<summary><b>Q: 这个项目会发请求压垮 B 站吗？</b></summary>

A: 默认轮询间隔保守（10~30 s），加 4 worker 限流（见 `backend/app/core/rate_limiter.py`）。这是**只读**应用，不要拿脚本去刷接口。
</details>

## 🧪 CI

每次 push / PR 会自动跑：

- **后端**：`ruff check` + import smoke test
- **前端**：`npm run build`（包含 `vue-tsc` 类型检查）

详见 [`.github/workflows/ci.yml`](.github/workflows/ci.yml)。

## 📝 计划内但未做

详见 [ROADMAP.md](ROADMAP.md)。摘要：
- 📺 直播信息监控（房间号 / 礼物 / 大航海）
- 📊 可视化增强（缩放 / 多图联动 / 热力图 / 桑基图）
- 📥 CSV 导出
- 👤 UP 主聚合分析
- 📱 移动端适配 / 🐳 Docker / 🧪 E2E 测试

## 🤝 贡献

PR 欢迎！提交前请看 [PR 模板](.github/PULL_REQUEST_TEMPLATE.md)。建议顺序：fork → 新分支 → 改完 push → 开 PR。

## 📜 License

[MIT](LICENSE) · 2026 Wonly-sun

> ⚠️ 本项目仅供学习与本地研究使用，请勿用于商业爬虫或对 B 站造成负载压力的行为。
