<template>
  <div>
    <div class="section-title">
      <span class="no">§</span>
      <span>志序</span>
      <span class="en">ABOUT</span>
    </div>

    <article class="panel" style="max-width: 760px; margin: 0 auto">
      <p style="text-indent: 2em; margin: 0 0 12px">
        《哔哩哔哩观测志》者，乃以数据之法，观当下影像传播之书也。
      </p>
      <p style="text-indent: 2em; margin: 0 0 12px">
        输入 BV 号，可索其条目；点击卷首热门，亦可入其卷。
        入卷之后，六维实时统计、趋势折线、弹幕词云俱陈于前。
      </p>
      <p style="text-indent: 2em; margin: 0">
        是书只读不发，不下视频、不发评论、不改原文。观者自观，得者自得。
      </p>

      <hr class="divider-double" />

      <dl style="display:grid; grid-template-columns: max-content 1fr; gap: 6px 18px; font-size: 14px">
        <dt style="color: var(--ink-3); letter-spacing: 0.16em">后端</dt>
        <dd>Python · FastAPI · SQLite · httpx · jieba</dd>
        <dt style="color: var(--ink-3); letter-spacing: 0.16em">前端</dt>
        <dd>Vue 3 · Vite · TypeScript · Pinia · Element Plus · ECharts</dd>
        <dt style="color: var(--ink-3); letter-spacing: 0.16em">实时</dt>
        <dd>WebSocket · 心跳 · 自动重连</dd>
        <dt style="color: var(--ink-3); letter-spacing: 0.16em">版本</dt>
        <dd>v0.1.0 · 卷一初刻</dd>
      </dl>
    </article>
  </div>
</template>
<script setup lang="ts"></script>