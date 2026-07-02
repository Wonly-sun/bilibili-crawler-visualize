<template>
  <div class="stat-grid">
    <div class="stat-card">
      <div class="label">播放量</div>
      <div class="value">{{ fmt(stat?.play) }}</div>
    </div>
    <div class="stat-card">
      <div class="label">点赞</div>
      <div class="value">{{ fmt(stat?.like) }}</div>
    </div>
    <div class="stat-card">
      <div class="label">投币</div>
      <div class="value">{{ fmt(stat?.coin) }}</div>
    </div>
    <div class="stat-card">
      <div class="label">收藏</div>
      <div class="value">{{ fmt(stat?.favorite) }}</div>
    </div>
    <div class="stat-card">
      <div class="label">转发</div>
      <div class="value">{{ fmt(stat?.share) }}</div>
    </div>
    <div class="stat-card">
      <div class="label">弹幕</div>
      <div class="value">{{ fmt(stat?.danmaku) }}</div>
    </div>
    <div class="stat-card">
      <div class="label">评论</div>
      <div class="value">{{ fmt(stat?.reply) }}</div>
    </div>
    <div class="stat-card accent">
      <div class="label">在线</div>
      <div class="value">{{ online ?? 0 }}</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { SnapshotItem } from "@/api/types";
import { formatCount } from "@/utils/format";

defineProps<{
  stat: SnapshotItem | null;
  online?: number;
}>();

const fmt = formatCount;
</script>