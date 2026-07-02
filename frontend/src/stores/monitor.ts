import { defineStore } from "pinia";
import { ref } from "vue";
import type {
  VideoMeta,
  SnapshotItem,
  DanmakuItem,
  CommentItem,
  MonitorStatus,
} from "@/api/types";

export const useMonitorStore = defineStore("monitor", () => {
  const bvid = ref<string>("");
  const meta = ref<VideoMeta | null>(null);
  const status = ref<MonitorStatus | null>(null);
  const snapshots = ref<SnapshotItem[]>([]);
  const danmaku = ref<DanmakuItem[]>([]);
  const comments = ref<CommentItem[]>([]);
  const wordcloud = ref<{ word: string; weight: number }[]>([]);
  const onlineNow = ref<number>(0);
  const latestStat = ref<SnapshotItem | null>(null);
  const health = ref<"ok" | "degraded" | "down">("ok");
  const healthMsg = ref<string>("");

  function reset(target: string) {
    // B 站 BV 号区分大小写，不做大小写转换
    bvid.value = target;
    meta.value = null;
    status.value = null;
    snapshots.value = [];
    danmaku.value = [];
    comments.value = [];
    wordcloud.value = [];
    onlineNow.value = 0;
    latestStat.value = null;
    health.value = "ok";
    healthMsg.value = "";
  }

  function pushSnapshot(s: SnapshotItem) {
    // 去重（按 ts）
    const idx = snapshots.value.findIndex((x) => x.ts === s.ts);
    if (idx >= 0) {
      snapshots.value[idx] = s;
    } else {
      snapshots.value.push(s);
    }
    // 限制最多 720 个
    if (snapshots.value.length > 720) {
      snapshots.value.splice(0, snapshots.value.length - 720);
    }
    latestStat.value = s;
    onlineNow.value = s.online;
  }

  function pushDanmaku(items: DanmakuItem[]) {
    danmaku.value = [...items.reverse(), ...danmaku.value].slice(0, 500);
  }

  function pushComments(items: CommentItem[]) {
    comments.value = [...items, ...comments.value].slice(0, 200);
  }

  function setHealth(ok: boolean, msg?: string) {
    health.value = ok ? "ok" : "degraded";
    healthMsg.value = msg || "";
  }

  return {
    bvid, meta, status, snapshots, danmaku, comments, wordcloud,
    onlineNow, latestStat, health, healthMsg,
    reset, pushSnapshot, pushDanmaku, pushComments, setHealth,
  };
});