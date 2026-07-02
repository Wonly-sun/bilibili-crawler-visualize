<template>
  <div class="danmaku-list" ref="listEl">
    <div v-for="d in items" :key="d.id" class="danmaku-item">
      <span class="time">〔{{ formatTime(d.send_time) }}〕</span>
      <span>{{ d.content }}</span>
    </div>
    <div
      v-if="!items.length"
      style="padding: 20px; text-align: center; color: var(--text-dim); letter-spacing: 0.3em"
    >
      暂无弹幕
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, nextTick } from "vue";
import type { DanmakuItem } from "@/api/types";
import { formatTime } from "@/utils/format";

const props = defineProps<{ items: DanmakuItem[] }>();

const listEl = ref<HTMLDivElement | null>(null);

watch(() => props.items.length, async () => {
  await nextTick();
});
</script>