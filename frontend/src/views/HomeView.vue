<template>
  <div>
    <div class="section-title">
      <span class="no">§</span>
      <span>卷一 · 热门视频</span>
      <span class="en">POPULAR · TODAY</span>
    </div>

    <div class="popular-filters">
      <button
        v-for="f in filters"
        :key="f.value"
        :class="['chip', { active: activeFilter === f.value }]"
        @click="activeFilter = f.value"
      >
        {{ f.label }} <span v-if="f.count" style="opacity:.6;margin-left:4px">({{ f.count }})</span>
      </button>
    </div>

    <div v-if="error" class="banner">{{ error }}</div>

    <div v-if="loading" class="panel">
      <p style="text-align:center; color: var(--text-dim); letter-spacing: 0.3em">
        尚在检索 · · ·
      </p>
    </div>

    <div v-else-if="visibleItems.length" class="popular-grid">
      <PopularCard v-for="item in visibleItems" :key="item.bvid" :item="item" />
    </div>

    <div v-else class="panel">
      <p style="text-align:center; color: var(--text-dim); letter-spacing: 0.3em">
        未获条目 · 请稍候再试
      </p>
    </div>

    <hr class="divider-double" />

    <p style="text-align:center; color: var(--ink-3); font-size: 12px; letter-spacing: 0.2em">
      数据源 · api.bilibili.com/x/web-interface/view
      <span v-if="fetchedAt"> · 更新于 {{ formatDateTime(fetchedAt) }}</span>
      <span v-if="cached"> · 取自本地缓存</span>
    </p>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { api } from "@/api";
import type { PopularItem } from "@/api/types";
import PopularCard from "@/components/PopularCard.vue";
import { formatDateTime } from "@/utils/format";

const items = ref<PopularItem[]>([]);
const loading = ref(true);
const error = ref<string>("");
const cached = ref(false);
const fetchedAt = ref<string>("");
const activeFilter = ref<string>("全部");

async function load() {
  loading.value = true;
  error.value = "";
  try {
    const r = await api.popular(20);
    items.value = r.items;
    cached.value = r.cached;
    fetchedAt.value = r.fetched_at;
  } catch (e: any) {
    error.value = e.message || "加载失败";
  } finally {
    loading.value = false;
  }
}

/* —— 分类筛选（客户端按 tname 简单归并） —— */
const filters = computed(() => {
  const counter = new Map<string, number>();
  for (const it of items.value) {
    const k = bucketOf(it.tname);
    counter.set(k, (counter.get(k) || 0) + 1);
  }
  const list = [{ label: "全部", value: "全部", count: items.value.length }];
  for (const [k, n] of counter) {
    if (k === "其他") continue;
    list.push({ label: k, value: k, count: n });
  }
  list.push({ label: "其他", value: "其他", count: counter.get("其他") || 0 });
  return list;
});

function bucketOf(tname: string): string {
  if (!tname) return "其他";
  if (/动画|动漫/.test(tname)) return "动画";
  if (/知识|科普|科技|数码|教程/.test(tname)) return "知识";
  if (/游戏/.test(tname)) return "游戏";
  if (/音乐/.test(tname)) return "音乐";
  if (/生活|美食|旅行|运动|动物|手工|日常/.test(tname)) return "生活";
  if (/娱乐|明星|鬼畜/.test(tname)) return "娱乐";
  if (/影视|电影|电视剧|纪录片/.test(tname)) return "影视";
  return "其他";
}

const visibleItems = computed(() => {
  if (activeFilter.value === "全部") return items.value;
  return items.value.filter((it) => bucketOf(it.tname) === activeFilter.value);
});

onMounted(load);
</script>