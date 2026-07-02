<template>
  <router-link :to="`/monitor/${item.bvid}`" class="popular-card">
    <span class="rank-seal">No.{{ pad(item.rank) }}</span>
    <div class="frame">
      <!-- 主源：本地缓存；二级：B 站 CDN；终极：占位 -->
      <img
        v-if="coverSrc"
        class="cover"
        :src="coverSrc"
        :alt="item.title"
        @error="onCoverError"
        loading="lazy"
        referrerpolicy="no-referrer"
      />
      <div v-else class="cover-fallback">
        <span>封面待取</span>
        <small>{{ item.bvid.slice(-6) }}</small>
      </div>
    </div>
    <div class="info">
      <div class="title" :title="item.title">{{ item.title }}</div>
      <div class="meta">
        <span class="author" :title="item.author">{{ item.author }}</span>
        <span>{{ item.tname || "—" }}</span>
      </div>
      <div class="meta">
        <span>▶ {{ formatCount(item.play) }}</span>
        <span>⏱ {{ formatDuration(item.duration) }}</span>
      </div>
    </div>
  </router-link>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import type { PopularItem } from "@/api/types";
import { formatCount, formatDuration } from "@/utils/format";

const props = defineProps<{ item: PopularItem }>();

// 0=本地缓存；1=B 站 CDN；2=占位符
const stage = ref<0 | 1 | 2>(0);
const fallback = ref(false);

const coverSrc = computed(() => {
  if (stage.value === 2) return "";
  if (stage.value === 1) return props.item.pic;
  // stage 0：本地有就用本地，否则直接走 CDN
  return props.item.cover_local || props.item.pic;
});

function onCoverError(e: Event) {
  if (stage.value === 0) {
    // 本地 404 → 切到 B 站 CDN
    stage.value = 1;
    (e.target as HTMLImageElement).src = props.item.pic;
  } else if (stage.value === 1) {
    // CDN 也不行 → 占位
    stage.value = 2;
    fallback.value = true;
  }
}

function pad(n: number): string {
  return String(n).padStart(2, "0");
}
</script>

<style scoped>
.cover-fallback {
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
.cover-fallback span {
  font-family: var(--font-serif);
  font-size: 13px;
  letter-spacing: 0.4em;
}
.cover-fallback small {
  font-family: var(--font-mono);
  font-size: 11px;
  letter-spacing: 0.06em;
  color: var(--cinnabar);
}
</style>