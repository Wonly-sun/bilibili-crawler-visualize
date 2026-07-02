<template>
  <div>
    <div class="section-title">
      <span class="no">§</span>
      <span>卷二 · 视频观测</span>
      <span class="en">DATA ANALYSIS</span>
    </div>

    <HealthBanner :health="store.health" :message="store.healthMsg" />

    <!-- 失效 BV 横幅（可关闭，提供返回入口） -->
    <div v-if="metaError && bannerOpen" class="banner banner-error">
      <div class="banner-body">
        <strong>条目失效</strong> · {{ metaError }}
        <div style="margin-top: 6px; color: var(--ink-3); font-size: 12px">
          该 BV 在 B 站已不可访问（可能已被 UP 主删除 / 投稿失效），
          监控任务在拉取元信息失败后已停止，不会再有实时数据流入。
        </div>
      </div>
      <div class="banner-actions">
        <router-link to="/" class="ink-link">← 返回卷首</router-link>
        <button class="banner-close" @click="bannerOpen = false" title="关闭">×</button>
      </div>
    </div>

    <!-- 顶部状态条：BV / 运行状态 / 操作 -->
    <div class="monitor-status-bar">
      <span class="seal-mini">BV · {{ bvid || "—" }}</span>
      <span :class="['seal-mini', { muted: !isRunning }]">
        {{ monitorStateLabel }}
      </span>
      <span class="stat-tally">
        快照 <span>{{ store.status?.total_snapshots ?? 0 }}</span>
        · 弹幕 <span>{{ store.status?.total_danmaku ?? 0 }}</span>
        · 评论 <span>{{ store.status?.total_comments ?? 0 }}</span>
      </span>
      <span style="flex:1"></span>
      <el-button v-if="canStart" size="small" :loading="starting" @click="startMonitor">
        启动监控
      </el-button>
      <el-button v-else-if="isRunning" size="small" type="danger" @click="stopMonitor">停止</el-button>
      <el-button size="small" :loading="loadingMeta" :disabled="deadBV" @click="loadMeta">重试元信息</el-button>
      <router-link to="/" class="ink-link">← 返回卷首</router-link>
    </div>

    <!-- 头部 -->
    <header class="monitor-head">
      <div class="cover-frame">
        <img
          v-if="coverSrc"
          :src="coverSrc"
          :alt="store.meta?.title || bvid"
          @error="onCoverError"
          referrerpolicy="no-referrer"
        />
        <div v-else class="cover-placeholder">
          <span>封面待取</span>
          <small v-if="bvid">{{ bvid.slice(-6) }}</small>
        </div>
      </div>
      <div class="head-text">
        <h2>{{ store.meta?.title || `BV · ${bvid}` }}</h2>
        <div class="meta-line" v-if="store.meta">
          BV · {{ store.meta.bvid }} &nbsp; │ &nbsp;
          UP · {{ store.meta.owner_name || "—" }} &nbsp; │ &nbsp;
          分区 · {{ store.meta.tname || "—" }} &nbsp; │ &nbsp;
          时长 · {{ formatDuration(store.meta.duration) }} &nbsp; │ &nbsp;
          {{ store.meta.pubdate ? formatPubdate(store.meta.pubdate) : "" }}
        </div>
        <div class="meta-line" v-else-if="deadBV">
          BV · {{ bvid }} &nbsp; │ &nbsp;
          <span style="color: var(--cinnabar)">条目在 B 站已不可访问 · 无实时数据</span>
        </div>
        <div class="meta-line" v-else>
          BV · {{ bvid }} &nbsp; │ &nbsp;
          <span style="color: var(--ink-3)">元信息加载中 · 监控启动后将自动拉取</span>
        </div>
        <p v-if="store.meta?.desc" class="head-desc">{{ store.meta.desc }}</p>
      </div>
    </header>

    <div v-if="metaError" class="banner">
      元信息接口失败：{{ metaError }} · 已自动启动监控，仍可观测实时数据
    </div>

    <!-- §一 · 实时六维 -->
    <section class="panel">
      <h3 class="panel-title">
        <span class="fig">§ 一</span>实时六维
        <span style="margin-left:auto; font-family: var(--font-mono); font-size: 11px; letter-spacing: 0.04em; color: var(--ink-3)">
          TABLE 1 · CORE METRICS
        </span>
      </h3>
      <StatCards :stat="store.latestStat" :online="store.onlineNow" />
    </section>

    <!-- §二 · 趋势图 -->
    <section class="panel">
      <h3 class="panel-title">
        <span class="fig">§ 二</span>趋势图
        <span style="margin-left:auto; font-family: var(--font-mono); font-size: 11px; letter-spacing: 0.04em; color: var(--ink-3)">
          FIGURE 1 · TREND · {{ store.snapshots.length }} pts
        </span>
      </h3>
      <div v-if="!store.snapshots.length" class="empty-tip">
        <p>暂无历史快照 · 监控运行后将自动累积</p>
      </div>
      <TrendChart v-else :snapshots="store.snapshots" />
    </section>

    <!-- §三 · 弹幕与评论 -->
    <section style="display:grid; grid-template-columns: 1fr 1fr; gap: 22px">
      <div class="panel">
        <h3 class="panel-title">
          <span class="fig">§ 三 · 上</span>弹幕流
        </h3>
        <DanmakuStream :items="store.danmaku" />
      </div>
      <div class="panel">
        <h3 class="panel-title">
          <span class="fig">§ 三 · 下</span>评论
        </h3>
        <CommentList :items="store.comments" />
      </div>
    </section>

    <!-- §四 · 词云 -->
    <section class="panel">
      <h3 class="panel-title">
        <span class="fig">§ 四</span>词云
        <span style="margin-left:auto; font-family: var(--font-mono); font-size: 11px; letter-spacing: 0.04em; color: var(--ink-3)">
          FIGURE 2 · WORD CLOUD · {{ store.wordcloud.length }} tokens
        </span>
      </h3>
      <div v-if="!store.wordcloud.length" class="empty-tip">
        <p>暂无词频数据 · 待弹幕/评论累积后自动生成</p>
      </div>
      <WordCloud v-else :data="store.wordcloud" />
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from "vue";
import { useRoute } from "vue-router";
import { api } from "@/api";
import type { WsEnvelope, SnapshotItem, DanmakuItem, CommentItem } from "@/api/types";
import { useMonitorStore } from "@/stores/monitor";
import { useWsMonitor } from "@/composables/useWsMonitor";
import StatCards from "@/components/StatCards.vue";
import TrendChart from "@/components/TrendChart.vue";
import DanmakuStream from "@/components/DanmakuStream.vue";
import CommentList from "@/components/CommentList.vue";
import WordCloud from "@/components/WordCloud.vue";
import HealthBanner from "@/components/HealthBanner.vue";
import { formatDuration, formatPubdate } from "@/utils/format";

const route = useRoute();
const store = useMonitorStore();

const bvid = computed(() => (route.params.bvid as string || ""));
const isRunning = computed(() => store.status?.status === "running");
const hasError = computed(() => !!store.status?.last_error);
const deadBV = computed(() => hasError.value || !!metaError.value);
const canStart = computed(() => !isRunning.value);
const monitorStateLabel = computed(() => {
  if (hasError.value) return "已停止（条目失效）";
  if (isRunning.value) return "监控中";
  if (deadBV.value) return "条目失效";
  return "未启动";
});
const starting = ref(false);
const loadingMeta = ref(false);
const metaError = ref<string>("");
const bannerOpen = ref(true);

// —— 封面三层 fallback —— 本地缓存 → B站 CDN → 占位符
const coverSrc = ref<string>("");
const coverStage = ref<0 | 1 | 2>(0); // 0=local 1=remote 2=fallback

function rebuildCoverSrc() {
  coverStage.value = 0;
  coverSrc.value = store.meta?.cover_local || "";
}
watch(() => store.meta, rebuildCoverSrc, { immediate: false });

function onCoverError(_e: Event) {
  if (coverStage.value === 0 && store.meta?.cover_url) {
    coverStage.value = 1;
    coverSrc.value = store.meta.cover_url;
  } else if (coverStage.value !== 2) {
    coverStage.value = 2;
    coverSrc.value = "";
  }
}

function onWsMessage(env: WsEnvelope) {
  if (env.type === "snapshot") {
    store.pushSnapshot(env.payload as SnapshotItem);
  } else if (env.type === "danmaku") {
    store.pushDanmaku(env.payload as DanmakuItem[]);
    scheduleWordCloudRefresh();
  } else if (env.type === "comment") {
    store.pushComments(env.payload as CommentItem[]);
    scheduleWordCloudRefresh();
  } else if (env.type === "health") {
    store.setHealth(env.payload.ok, env.payload.msg);
  }
}

// 弹幕/评论到达后 3 秒防抖重拉词云，避免每条弹幕触发一次
let wordCloudTimer: number | null = null;
function scheduleWordCloudRefresh() {
  if (wordCloudTimer != null) clearTimeout(wordCloudTimer);
  wordCloudTimer = window.setTimeout(() => {
    wordCloudTimer = null;
    if (bvid.value) refreshWordCloud();
  }, 3000);
}

async function refreshWordCloud() {
  try {
    const wc = await api.wordcloud(bvid.value, 150, "both");
    store.wordcloud = wc;
  } catch {
    // ignore
  }
}

const { connect, disconnect } = useWsMonitor(() => store.bvid, onWsMessage);

async function loadMeta() {
  if (!bvid.value) return;
  loadingMeta.value = true;
  metaError.value = "";
  bannerOpen.value = true;
  try {
    store.meta = await api.video(bvid.value);
    rebuildCoverSrc();
    // meta 拉到了，重置 banner
    metaError.value = "";
  } catch (e: any) {
    metaError.value = e?.message || "未知错误";
    if (!store.meta) {
      store.meta = {
        bvid: bvid.value,
        aid: 0,
        title: "",
        desc: "",
        cover_url: "",
        cover_local: null,
        duration: 0,
        pubdate: 0,
        tname: "",
        owner_mid: 0,
        owner_name: "",
        owner_face: "",
      };
    }
  } finally {
    loadingMeta.value = false;
  }
}

async function loadHistory() {
  if (!bvid.value) return;
  try {
    const [snaps, dms, cms, wc] = await Promise.all([
      api.snapshots(bvid.value, 720),
      api.danmaku(bvid.value, 1, 100),
      api.comments(bvid.value, 1, 50),
      api.wordcloud(bvid.value, 150, "both").catch(() => []),
    ]);
    store.snapshots = snaps.slice().reverse();
    store.danmaku = dms;
    store.comments = cms;
    store.wordcloud = wc;
    if (store.snapshots.length) {
      store.latestStat = store.snapshots[store.snapshots.length - 1];
      store.onlineNow = store.latestStat?.online ?? 0;
    }
  } catch (e) {
    console.warn("history error", e);
  }
}

async function ensureMonitorRunning() {
  if (!bvid.value) return;
  // 查当前状态
  try {
    store.status = await api.monitorStatus(bvid.value);
  } catch {
    store.status = null;
  }
  // 如果已经因为 BV 失效停在 error 态，先清理掉，避免占着任务槽
  if (store.status && store.status.last_error) {
    try { await api.monitorStop(bvid.value); } catch { /* ignore */ }
    store.status = null;
    return;
  }
  if (store.status?.status === "running") {
    return;
  }
  starting.value = true;
  try {
    await api.monitorStart(bvid.value);
    try {
      store.status = await api.monitorStatus(bvid.value);
    } catch {
      // ignore
    }
  } catch (e: any) {
    console.warn("monitorStart failed", e);
  } finally {
    starting.value = false;
  }
}

let wordCloudFallbackTimer: number | null = null;
let wordCloudPollTimer: number | null = null;
function clearWordCloudTimers() {
  if (wordCloudTimer != null) { clearTimeout(wordCloudTimer); wordCloudTimer = null; }
  if (wordCloudFallbackTimer != null) { clearTimeout(wordCloudFallbackTimer); wordCloudFallbackTimer = null; }
  if (wordCloudPollTimer != null) { clearInterval(wordCloudPollTimer); wordCloudPollTimer = null; }
}

async function loadAll(bvidStr: string) {
  disconnect();
  clearWordCloudTimers();
  const target = bvidStr;
  store.reset(target);
  // 三件事并行：元信息、历史快照、确保监控运行
  await Promise.allSettled([
    loadMeta(),
    loadHistory(),
    ensureMonitorRunning(),
  ]);
  connect();
  // 30s 后再拉一次词云 —— 给 monitor 一点时间累积弹幕/评论
  wordCloudFallbackTimer = window.setTimeout(() => {
    wordCloudFallbackTimer = null;
    if (bvid.value) refreshWordCloud();
  }, 30000);
  // 之后每 60s 兜底刷一次
  wordCloudPollTimer = window.setInterval(() => {
    if (bvid.value && store.meta) refreshWordCloud();
  }, 60000);
}

async function startMonitor() {
  if (!bvid.value) return;
  await ensureMonitorRunning();
}

async function stopMonitor() {
  if (!bvid.value) return;
  try {
    await api.monitorStop(bvid.value);
    store.status = await api.monitorStatus(bvid.value);
  } catch (e: any) {
    alert(e.message);
  }
}

watch(
  () => route.params.bvid,
  (next) => {
    if (typeof next === "string" && next) loadAll(next);
  },
);

onMounted(() => {
  if (bvid.value) loadAll(bvid.value);
});

onBeforeUnmount(() => {
  disconnect();
  clearWordCloudTimers();
});
</script>

<style scoped>
.banner-error {
  display: flex;
  align-items: flex-start;
  gap: 18px;
  border-left-width: 4px;
  padding-right: 14px;
}
.banner-error::before { content: "✕ 条目失效"; }
.banner-error .banner-body { flex: 1; line-height: 1.6; }
.banner-error .banner-actions {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 8px;
  flex: 0 0 auto;
}
.banner-close {
  background: transparent;
  border: 1px solid var(--paper-line);
  width: 24px;
  height: 24px;
  line-height: 1;
  font-size: 16px;
  cursor: pointer;
  color: var(--ink-3);
  font-family: var(--font-serif);
}
.banner-close:hover { color: var(--cinnabar); border-color: var(--cinnabar); }

.monitor-status-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 18px;
  margin-bottom: 16px;
  background: #fff8e6;
  border: 1px solid var(--paper-line);
  border-left: 3px solid var(--cinnabar);
}
.monitor-status-bar .stat-tally {
  font-family: var(--font-mono);
  font-size: 12px;
  color: var(--ink-3);
  letter-spacing: 0.04em;
}
.monitor-status-bar .stat-tally span { color: var(--cinnabar); }

.cover-placeholder {
  width: 100%;
  aspect-ratio: 16 / 10;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background:
    repeating-linear-gradient(
      45deg,
      #d9caa3 0,
      #d9caa3 8px,
      #e6dab9 8px,
      #e6dab9 16px
    );
  color: var(--ink-3);
}
.cover-placeholder span {
  font-family: var(--font-serif);
  font-size: 13px;
  letter-spacing: 0.4em;
}
.cover-placeholder small {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.06em;
  color: var(--cinnabar);
}

.head-desc {
  color: var(--ink-3);
  font-size: 13px;
  line-height: 1.7;
  margin: 8px 0 0;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.empty-tip {
  padding: 60px 20px;
  text-align: center;
  color: var(--ink-3);
  font-size: 13px;
  letter-spacing: 0.32em;
  background: rgba(176, 138, 62, 0.06);
  border: 1px dashed var(--paper-line);
}
.empty-tip p { margin: 0; }
</style>