<template>
  <div class="input-row">
    <el-input
      v-model="bvid"
      placeholder="输入 BV 号（BV1xxxxxxxxxx）"
      clearable
      size="large"
      @keyup.enter="onStart"
    >
      <template #prefix>
        <el-icon><VideoCamera /></el-icon>
      </template>
    </el-input>
    <el-button
      type="primary"
      size="large"
      :loading="starting"
      :disabled="!isValid"
      @click="onStart"
    >
      {{ starting ? "启动中…" : "开始监控" }}
    </el-button>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "@/api";

const emit = defineEmits<{ (e: "started", bvid: string): void }>();

const router = useRouter();
const bvid = ref<string>("");
const starting = ref(false);

const isValid = computed(() => /^BV[1-9A-HJ-NP-Za-km-z]{10}$/i.test(bvid.value.trim()));

async function onStart() {
  if (!isValid.value || starting.value) return;
  starting.value = true;
  try {
    const target = bvid.value.trim();
    await api.monitorStart(target);
    emit("started", target);
    router.push({ name: "monitor", params: { bvid: target } });
  } catch (e: any) {
    alert("启动失败：" + (e.message || "未知错误"));
  } finally {
    starting.value = false;
  }
}
</script>