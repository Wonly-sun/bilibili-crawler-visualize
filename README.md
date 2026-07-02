# B 站视频爬虫 + 实时可视化监控

一个本地运行的 Bilibili 视频数据实时爬取与可视化平台。输入 BV 号即可对一个视频做深度实时监控，观看播放量、点赞、投币、收藏、转发、弹幕、评论、在线人数的变化。

## ✨ 功能

- **主页**：展示 B 站近期热门视频瀑布流（封面 + 标题 + 播放量 + UP 主），点击任意卡片跳转到监控详情页
- **监控详情**：
  - 输入 BV 号 → 一键启动后台监控任务
  - 6 项核心数据卡片（播放/点赞/投币/收藏/转发/弹幕/评论）实时刷新 + 在线人数
  - 多系列折线图展示历史趋势（ECharts）
  - 弹幕瀑布流（实时 + 历史 500 条）
  - 评论列表（实时 + 历史 200 条）
  - 弹幕 + 评论合并词云（jieba 分词 + ECharts wordcloud）
- **实时通道**：WebSocket 推送 + 心跳 + 自动重连

## 🏗️ 技术栈

**后端**：Python 3.10 + FastAPI + SQLite（SQLAlchemy 异步）+ httpx + jieba + 自研 WBI 签名 + 手写 protobuf 解析

**前端**：Vue 3 + Vite + TypeScript + Pinia + Vue Router + Element Plus + ECharts 5 + echarts-wordcloud

## 📁 目录结构

```
BilBil_video_crawl_visualize/
├── backend/
│   ├── app/
│   │   ├── main.py             FastAPI 入口
│   │   ├── config.py           .env 读取
│   │   ├── api/                REST + WS 端点
│   │   ├── services/           B 站客户端、监控任务、词云、封面下载、protobuf
│   │   ├── models/             SQLAlchemy ORM + Pydantic schema
│   │   └── core/               广播器、限流、日志
│   ├── data/                   运行时：bili.db + covers/*.jpg
│   ├── requirements.txt
│   └── .env.example
│
└── frontend/
    ├── src/
    │   ├── views/              HomeView / MonitorView / AboutView / NotFoundView
    │   ├── components/         StatCards / TrendChart / DanmakuStream / CommentList / WordCloud / VideoInput / PopularCard / HealthBanner
    │   ├── stores/             Pinia monitor store
    │   ├── composables/        useWsMonitor (WS 重连)
    │   ├── api/                axios + 类型
    │   └── utils/              format
    ├── package.json
    └── vite.config.ts          proxy /api → 8000, /ws → 8000
```

## 🚀 快速开始

### 1. 后端

```bash
cd backend
# Python 3.10，推荐使用已有 .venv
../.venv/Scripts/python.exe -m pip install -r requirements.txt
../.venv/Scripts/python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

首次启动会自动在 `data/` 创建 SQLite 数据库和 `covers/` 目录。

### 2. 前端

```bash
cd frontend
npm install
npm run dev
# 浏览器打开 http://127.0.0.1:5173
```

Vite 会把 `/api`、`/static`、`/ws` 反代到后端 8000。

### 3. （可选）登录 Cookie

编辑 `backend/.env`：

```
SESSDATA=xxxxxxxxxxxxxxxxxxxxxxxxxxxx
BUVID3=xxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

填入后评论接口可以拿到全量数据，不填也能跑但评论/弹幕会被风控限流。

## 🔌 主要接口

| Method | Path | 说明 |
|---|---|---|
| GET | `/api/health` | 健康检查 |
| GET | `/api/popular?limit=20` | 热门视频（10 分钟缓存） |
| GET | `/api/video/{bvid}` | 视频元信息（首次会下载封面） |
| GET | `/static/covers/{bvid}.jpg` | 本地封面 |
| POST | `/api/monitor/start` body `{bvid}` | 启动监控 |
| POST | `/api/monitor/stop` body `{bvid}` | 停止监控 |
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

## ⏱ 轮询节奏（默认，可在 .env 调整）

| 指标 | 间隔 |
|---|---|
| 统计（播放/点赞/...） | 10s |
| 在线人数 | 15s |
| 弹幕 | 30s |
| 评论 | 30s |
| 热门缓存 | 600s |

## ⚠️ 注意事项

- 这是**只读**应用，不发评论、不下视频、不登录用户态。
- 匿名（无 SESSDATA）模式下评论接口会被 B 站风控，前端会用降级横幅提示。
- 后端进程重启后，内存中的监控任务会丢失（DB 数据保留），需要重新 `POST /api/monitor/start`。
- 单机本地演示用，目标桌面 ≥1280 px。

## 🧪 已验证的 BV 号（测试用）

- `BV1GJ411X7H7` — 老视频，6+ 弹幕，少量评论
- 主页热门列表里能点开的视频基本都可用

## 📝 计划内但未做

- 用户扫码登录（当前只支持 .env 静态填 Cookie）
- UP 主聚合分析页
- 移动端适配
- 自动 E2E 测试
- Docker / 生产部署

## 🚧 后续可拓展方向

### 1. Bilibili 直播信息监控

把现有"视频监控"能力延伸到直播间：输入房间号（短号 `123` 或长号 `22816103`）即可对一个主播的开播状态、热度、人气、弹幕、礼物流水做实时追踪。

**核心数据指标**
- 在线观众数、热度值（`online` / `popularity`）
- 主播信息：UID、昵称、头像、粉丝团
- 弹幕滚动流（与视频监控共用 `/ws/danmaku` 通道，扩展 `room_id` 字段）
- 礼物事件：`gift_id`、`gift_name`、`num`、`price`、`user`
- 大航海（舰长 / 提督 / 总督）上下船事件
- 开播 / 下播事件推送

**实现思路**

| 层 | 实现 |
|---|---|
| 客户端 | 在 `backend/app/services/bili_live.py` 新增 `BiliLiveClient`，基于 B 站直播开放接口：<br>· `https://api.live.bilibili.com/room/v1/Room/get_info` 获取房间元数据<br>· `https://api.live.bilibili.com/xlive/web-room/v1/dMmsg/getdmByPlayBackId` 补弹幕<br>· 弹幕+消息走 WebSocket：`wss://broadcastlv.chat.bilibili.com:2245/sub`（自研 protobuf 解码，复用现有 `app/proto/*.proto` 的 parser） |
| ORM | `live_snapshots`、`live_danmaku`、`live_gifts`、`live_guard_events` 四张表，沿用 SQLAlchemy 异步基类 |
| 服务 | `live_monitor.py` 提供 `start(room_id, interval=5)` / `stop(room_id)`，参考 `video_monitor.py` 的任务调度模型 |
| API | `POST /api/live/start` `GET /api/live/{room_id}/status` `GET /api/live/{room_id}/gifts?limit=500` `WS /ws/live/{room_id}` |
| 队列 | 礼物事件高并发时走 `asyncio.Queue` 批量 flush，避免 SQLAlchemy 频繁事务提交 |

### 2. 可交互可视化

在原 ECharts 折线图基础上加入更细的交互能力：

- **缩放 / 拖动**：`dataZoom: [{ type: 'inside' }, { type: 'slider' }]` 让用户框选时间段放大查看；
- **十字光标**：`tooltip: { trigger: 'axis' }` + `axisPointer: { link: [{ xAxisIndex: 'all' }] }`，多图联动（播放量 + 弹幕 + 礼物金额三图同时高亮）；
- **维度切换**：点选 legend 项即可显示/隐藏对应曲线，支持按住 shift 多选对比；
- **时间粒度切换**：5s / 30s / 5min / 1h 自适应聚合（前端基于 `dayjs().startOf(...)` 分桶），避免数据点过密卡顿；
- **弹幕热力图**：横轴时间、纵轴"开播后第 N 分钟"，颜色深浅 = 弹幕量密度，快速看出哪一段最炸；
- **点击穿透**：点击折线图上某个时间点 → 自动滚动弹幕/评论/词云到该时刻的快照，新加 `<LiveMoment>` 组件；
- **导出图片**：右上角加 📷 按钮调用 `echartsInstance.getDataURL()` 一键导出 PNG；
- **礼物桑基图**：用 ECharts sankey 展示 `主播 → 礼物种类 → 送礼用户` 的流向。

### 3. 信息本地保存为 CSV

让用户能把监控到的数据"下载带回家"做二次分析：

**CSV 文件结构**（每个房间/视频一个文件，放 `backend/data/exports/`）

| 文件 | 列 |
|---|---|
| `{room_id}_snapshots.csv` | `ts, online, popularity, danmaku_count, gift_total_coin` |
| `{room_id}_danmaku.csv` | `ts, uid, username, content, medal_level, medal_name` |
| `{room_id}_gifts.csv` | `ts, uid, username, gift_id, gift_name, num, unit_price, total_coin, is_paid` |
| `{room_id}_guards.csv` | `ts, uid, username, guard_level(1=总督/2=提督/3=舰长), action(join/leave)` |
| `{bv_id}_snapshots.csv` | `ts, view, like, coin, fav, share, danmaku, reply, online` |

**实现路径**

1. 内存缓冲：监控任务在 `flush()` 里同时写 SQLite 和 `csv.DictWriter`（`newline=""`，UTF-8 BOM 兼容 Excel 打开中文）；
2. 自动切文件：单文件 > 50 MB 或 24h 触发滚动 `..._part2.csv`，配合 `_manifest.json` 记录切片；
3. 导出 API：
   - `GET /api/export/{kind}/{bvid_or_room_id}.csv?from=&to=` 流式 `StreamingResponse`（`text/csv; charset=utf-8`）按时间窗口切片；
   - `GET /api/exports/list` 列出已落盘的 `*.csv` 提供"打包下载"：`zipfile.ZipFile` 输出 `application/zip`；
4. 前端按钮：监控页右上 `<el-button icon="Download">` → 弹时间范围选择器 → 调 `/api/export/...`；
5. 编码兜底：导出时附带 `.csv` 同名 `.json` schema 文件，描述列含义 + 单位，避免后续分析时翻文档。

> 复用建议：`csv_export.py` 做成通用函数 `(rows, columns, out_path)`，视频和直播两个监控器共用，避免重复实现。

### 优先级建议

按价值/工时估算，建议落地顺序：**① 直播监控（最大新功能）→ ③ CSV 导出（小型闭环）→ ② 可交互可视化（持续打磨体验）**。其中 ② 里的"十字光标多图联动""礼物桑基图""弹幕热力图"可以单点 PR 形式逐步上线，不必一次性做完。