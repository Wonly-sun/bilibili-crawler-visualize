import { http } from "./http";
import type {
  HealthResponse,
  VideoMeta,
  PopularResponse,
  SnapshotItem,
  DanmakuItem,
  CommentItem,
  MonitorStatus,
  MonitorStartResponse,
} from "./types";

export const api = {
  health: () => http.get<HealthResponse>("/health").then((r) => r.data),

  popular: (limit = 20) =>
    http.get<PopularResponse>("/popular", { params: { limit } }).then((r) => r.data),

  video: (bvid: string) =>
    http.get<VideoMeta>(`/video/${bvid}`).then((r) => r.data),

  monitorStart: (bvid: string) =>
    http
      .post<MonitorStartResponse>("/monitor/start", { bvid })
      .then((r) => r.data),

  monitorStop: (bvid: string) =>
    http.post<{ bvid: string; stopped: boolean }>("/monitor/stop", { bvid }).then((r) => r.data),

  monitorStatus: (bvid: string) =>
    http.get<MonitorStatus>(`/monitor/${bvid}/status`).then((r) => r.data),

  monitorList: () =>
    http.get<{ running: string[]; count: number }>("/monitor/list").then((r) => r.data),

  snapshots: (bvid: string, limit = 720) =>
    http.get<SnapshotItem[]>(`/monitor/${bvid}/snapshots`, { params: { limit } }).then((r) => r.data),

  danmaku: (bvid: string, page = 1, size = 50) =>
    http
      .get<DanmakuItem[]>(`/monitor/${bvid}/danmaku`, { params: { page, size } })
      .then((r) => r.data),

  comments: (bvid: string, page = 1, size = 30) =>
    http
      .get<CommentItem[]>(`/monitor/${bvid}/comments`, { params: { page, size } })
      .then((r) => r.data),

  wordcloud: (bvid: string, top = 150, source: "danmaku" | "comments" | "both" = "both") =>
    http
      .get<{ word: string; weight: number }[]>(`/monitor/${bvid}/wordcloud`, {
        params: { top, source },
      })
      .then((r) => r.data),
};