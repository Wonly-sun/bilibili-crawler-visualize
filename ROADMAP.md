# 🗺️ Roadmap · 后续可拓展方向

> 详细设计稿。`README.md` 只保留"已实现"内容，本文件专门规划未来工作。
> 优先级：⭐⭐⭐ 高 → ⭐⭐ 中 → ⭐ 低

---

## 1. 📺 Bilibili 直播信息监控（⭐⭐⭐ 高 · v2026072.0）

把现有"视频监控"能力延伸到直播间。输入房间号（短号 `123` 或长号 `22816103`）即可对一个主播的**开播状态、热度、人气、弹幕、礼物流水**做实时追踪。

### 核心数据指标

- 在线观众数、热度值（`online` / `popularity`）
- 主播信息：UID、昵称、头像、粉丝团
- 弹幕滚动流（与视频监控共用 `/ws/danmaku` 通道，扩展 `room_id` 字段）
- 礼物事件：`gift_id`、`gift_name`、`num`、`price`、`user`
- 大航海（舰长 / 提督 / 总督）上下船事件
- 开播 / 下播事件推送

### 实现思路

| 层 | 实现 |
|---|---|
| 客户端 | 在 `backend/app/services/bili_live.py` 新增 `BiliLiveClient`，基于 B 站直播开放接口：<br>· `https://api.live.bilibili.com/room/v1/Room/get_info` 获取房间元数据<br>· `https://api.live.bilibili.com/xlive/web-room/v1/dMmsg/getdmByPlayBackId` 补弹幕<br>· 弹幕+消息走 WebSocket：`wss://broadcastlv.chat.bilibili.com:2245/sub`（自研 protobuf 解码，复用现有 `app/proto/*.proto` 的 parser） |
| ORM | `live_snapshots`、`live_danmaku`、`live_gifts`、`live_guard_events` 四张表，沿用 SQLAlchemy 异步基类 |
| 服务 | `live_monitor.py` 提供 `start(room_id, interval=5)` / `stop(room_id)`，参考 `video_monitor.py` 的任务调度模型 |
| API | `POST /api/live/start` `GET /api/live/{room_id}/status` `GET /api/live/{room_id}/gifts?limit=500` `WS /ws/live/{room_id}` |
| 队列 | 礼物事件高并发时走 `asyncio.Queue` 批量 flush，避免 SQLAlchemy 频繁事务提交 |

---

## 2. 📊 可交互可视化增强（⭐⭐ 中 · v2026073.0）

在原 ECharts 折线图基础上加入更细的交互能力：

- **缩放 / 拖动**：`dataZoom: [{ type: 'inside' }, { type: 'slider' }]` 让用户框选时间段放大查看
- **十字光标**：`tooltip: { trigger: 'axis' }` + `axisPointer: { link: [{ xAxisIndex: 'all' }] }`，多图联动（播放量 + 弹幕 + 礼物金额三图同时高亮）
- **维度切换**：点选 legend 项即可显示/隐藏对应曲线，支持按住 shift 多选对比
- **时间粒度切换**：5s / 30s / 5min / 1h 自适应聚合（前端基于 `dayjs().startOf(...)` 分桶），避免数据点过密卡顿
- **弹幕热力图**：横轴时间、纵轴"开播后第 N 分钟"，颜色深浅 = 弹幕量密度，快速看出哪一段最炸
- **点击穿透**：点击折线图上某个时间点 → 自动滚动弹幕/评论/词云到该时刻的快照，新加 `<LiveMoment>` 组件
- **导出图片**：右上角加 📷 按钮调用 `echartsInstance.getDataURL()` 一键导出 PNG
- **礼物桑基图**：用 ECharts sankey 展示 `主播 → 礼物种类 → 送礼用户` 的流向

---

## 3. 📥 CSV 导出（⭐⭐ 中 · v2026072.x）

让用户能把监控到的数据"下载带回家"做二次分析。

### CSV 文件结构（每个房间/视频一个文件，放 `backend/data/exports/`）

| 文件 | 列 |
|---|---|
| `{room_id}_snapshots.csv` | `ts, online, popularity, danmaku_count, gift_total_coin` |
| `{room_id}_danmaku.csv` | `ts, uid, username, content, medal_level, medal_name` |
| `{room_id}_gifts.csv` | `ts, uid, username, gift_id, gift_name, num, unit_price, total_coin, is_paid` |
| `{room_id}_guards.csv` | `ts, uid, username, guard_level(1=总督/2=提督/3=舰长), action(join/leave)` |
| `{bv_id}_snapshots.csv` | `ts, view, like, coin, fav, share, danmaku, reply, online` |

### 实现路径

1. 内存缓冲：监控任务在 `flush()` 里同时写 SQLite 和 `csv.DictWriter`（`newline=""`，UTF-8 BOM 兼容 Excel 打开中文）
2. 自动切文件：单文件 > 50 MB 或 24h 触发滚动 `..._part2.csv`，配合 `_manifest.json` 记录切片
3. 导出 API：
   - `GET /api/export/{kind}/{bvid_or_room_id}.csv?from=&to=` 流式 `StreamingResponse`（`text/csv; charset=utf-8`）按时间窗口切片
   - `GET /api/exports/list` 列出已落盘的 `*.csv` 提供"打包下载"：`zipfile.ZipFile` 输出 `application/zip`
4. 前端按钮：监控页右上 `<el-button icon="Download">` → 弹时间范围选择器 → 调 `/api/export/...`
5. 编码兜底：导出时附带 `.csv` 同名 `.json` schema 文件，描述列含义 + 单位，避免后续分析时翻文档

> 复用建议：`csv_export.py` 做成通用函数 `(rows, columns, out_path)`，视频和直播两个监控器共用，避免重复实现。

---

## 4. 👤 UP 主聚合分析页（⭐ 低 · 待定）

- 输入 UP 主 UID → 拉取其最近 N 个视频
- 聚合展示：平均播放、爆款率、粉丝增长曲线、常用 tag 词云
- 视频之间横向对比（雷达图）

## 5. 📱 移动端适配（⭐ 低 · 待定）

- 现状：仅 ≥ 1280 px 桌面
- 计划：响应式断点 768 / 1024，监控页折叠左侧输入面板

## 6. 🐳 Docker / 生产部署（⭐ 低 · 待定）

- 单镜像：`Dockerfile` 多阶段（前端 build → 后端 serve static + API）
- `docker-compose.yml`：app + 反代

## 7. 🧪 自动 E2E 测试（⭐ 低 · 待定）

- 后端：pytest + httpx AsyncClient，覆盖主要 REST 端点
- 前端：Vitest 单测 + Playwright 跑关键路径（热门页加载、监控启动）

---

## 🎯 落地优先级建议

按 **价值 / 工时** 估算，**建议落地顺序**：
**① 直播监控（最大新功能）→ ③ CSV 导出（小型闭环）→ ② 可交互可视化（持续打磨体验）**

其中 ② 里的"十字光标多图联动 / 礼物桑基图 / 弹幕热力图"可以**单点 PR 形式逐步上线**，不必一次性做完。
