<template>
  <div>
    <header class="masthead">
      <div class="masthead-inner">
        <div class="title-block">
          <h1 class="masthead-title">哔哩哔哩观测志</h1>
          <p class="masthead-sub">— 以数据看当代影像传播 —</p>
        </div>
        <nav class="masthead-nav">
          <router-link to="/">卷首</router-link>
          <router-link to="/about">志序</router-link>
        </nav>
      </div>
    </header>

    <div class="container" style="padding-top: 0;">
      <!-- 主页固定浮动 BV 输入条（按号索骥） -->
      <aside v-if="isHome" class="floating-input">
        <span class="seal">志异</span>
        <span class="floating-label">按号索骥 · 粘贴 BV 号即可自动爬取</span>
        <input
          v-model="bvid"
          :class="{ invalid: invalidFlash }"
          placeholder="BV1xxxxxxxxxx"
          spellcheck="false"
          @keyup.enter="submit"
          @input="invalidFlash = false"
        />
        <button :disabled="!isValid" @click="submit">检 索</button>
      </aside>

      <main><router-view /></main>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "@/api";

const route = useRoute();
const router = useRouter();
const isHome = computed(() => route.path === "/");

const bvid = ref<string>("");
const invalidFlash = ref<boolean>(false);
const isValid = computed(() =>
  /^BV[1-9A-HJ-NP-Za-km-z]{10}$/i.test(bvid.value.trim()),
);

async function submit() {
  const target = bvid.value.trim();
  if (!isValid.value) {
    invalidFlash.value = true;
    setTimeout(() => (invalidFlash.value = false), 600);
    return;
  }
  try {
    await api.monitorStart(target);
    router.push({ name: "monitor", params: { bvid: target } });
  } catch (e: any) {
    invalidFlash.value = true;
    alert("检索失败：" + (e?.message || "未知错误"));
    setTimeout(() => (invalidFlash.value = false), 600);
  }
}
</script>