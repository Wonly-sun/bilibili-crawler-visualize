// 与后端 Pydantic schema 对应的 TS 类型。

export interface HealthResponse {
  status: string;
  logged_in: boolean;
  db_ready: boolean;
  active_monitors: number;
  ws_subscribers: number;
}

export interface VideoMeta {
  bvid: string;
  aid: number;
  title: string;
  desc: string;
  cover_url: string;
  cover_local: string | null;
  duration: number;
  pubdate: number;
  tname: string;
  owner_mid: number;
  owner_name: string;
  owner_face: string;
}

export interface PopularItem {
  rank: number;
  bvid: string;
  title: string;
  pic: string;
  cover_local: string | null;
  play: number;
  like: number;
  author: string;
  duration: number;
  pubdate: number;
  tname: string;
}

export interface PopularResponse {
  items: PopularItem[];
  fetched_at: string;
  cached: boolean;
}

export interface SnapshotItem {
  id: number;
  bvid: string;
  ts: string;
  play: number;
  danmaku: number;
  reply: number;
  like: number;
  coin: number;
  favorite: number;
  share: number;
  online: number;
}

export interface DanmakuItem {
  id: number;
  bvid: string;
  cid: number;
  progress_ms: number;
  send_time: number;
  user_hash: string;
  content: string;
  fetched_at: string;
}

export interface CommentItem {
  rpid: number;
  bvid: string;
  parent: number;
  root: number;
  mid: number;
  uname: string;
  avatar: string;
  message: string;
  like: number;
  ctime: number;
  fetched_at: string;
}

export interface MonitorStatus {
  bvid: string;
  status: string;
  started_at: string | null;
  stopped_at: string | null;
  last_error: string | null;
  total_snapshots: number;
  total_danmaku: number;
  total_comments: number;
}

export interface MonitorStartResponse {
  bvid: string;
  status: string;
  started_at: string;
}

// WS 信封
export type WsEnvelope =
  | { type: "hello"; ts: number; payload: { bvid: string; client_id: string; queue_size: number } }
  | { type: "snapshot"; ts: number; payload: SnapshotItem }
  | { type: "danmaku"; ts: number; payload: DanmakuItem[] }
  | { type: "comment"; ts: number; payload: CommentItem[] }
  | { type: "health"; ts: number; payload: { ok: boolean; msg?: string; degraded?: boolean } }
  | { type: "video_removed"; ts: number; payload: Record<string, never> }
  | { type: "pong"; ts: number; payload: Record<string, never> };