<template>
  <div class="comment-list">
    <div v-for="c in items" :key="c.rpid" class="comment-item">
      <div class="head">
        <el-avatar :size="26" :src="c.avatar" />
        <span class="name">{{ c.uname }}</span>
        <span class="time">〔{{ formatTime(c.ctime) }}〕</span>
      </div>
      <div class="msg">{{ c.message }}</div>
      <div class="like">赞 · {{ c.like }}</div>
    </div>
    <div
      v-if="!items.length"
      style="padding: 20px; text-align: center; color: var(--text-dim); letter-spacing: 0.3em"
    >
      暂无评论
    </div>
  </div>
</template>

<script setup lang="ts">
import type { CommentItem } from "@/api/types";
import { formatTime } from "@/utils/format";

defineProps<{ items: CommentItem[] }>();
</script>