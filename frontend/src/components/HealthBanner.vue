<template>
  <div v-if="visible" class="banner">
    {{ message }}
  </div>
</template>

<script setup lang="ts">
import { computed } from "vue";

const props = defineProps<{
  health: "ok" | "degraded" | "down";
  message?: string;
}>();

const visible = computed(() => props.health !== "ok");
const message = computed(() => {
  if (props.message) return props.message;
  if (props.health === "degraded") return "部分接口降级运行 · 未登录时评论/弹幕可能受限";
  return "数据通道异常";
});
</script>