<template>
  <div ref="chartEl" style="width: 100%; height: 340px"></div>
</template>

<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from "vue";
import * as echarts from "echarts";
import type { SnapshotItem } from "@/api/types";

const props = defineProps<{ snapshots: SnapshotItem[] }>();

// 古籍五色 —— 墨 · 朱砂 · 青砖 · 暗金 · 紫灰
const PALETTE = {
  ink:      "#1f1a17",
  cinnabar: "#a83232",
  celadon:  "#3c5a4f",
  gold:     "#b08a3e",
  plum:     "#6b4f5b",
  paper:    "#efe6d2",
  inkDim:   "#5b4a3a",
};

const chartEl = ref<HTMLDivElement | null>(null);
let chart: echarts.ECharts | null = null;

function buildOption() {
  const data = [...props.snapshots].sort(
    (a, b) => new Date(a.ts).getTime() - new Date(b.ts).getTime(),
  );
  const xs = data.map((d) =>
    new Date(d.ts).toLocaleTimeString("zh-CN", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    }),
  );
  return {
    backgroundColor: "transparent",
    color: [PALETTE.ink, PALETTE.cinnabar, PALETTE.celadon, PALETTE.gold, PALETTE.plum],
    textStyle: { color: PALETTE.ink, fontFamily: '"Noto Serif SC", serif' },
    grid: { left: 56, right: 24, top: 36, bottom: 32 },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "cross", lineStyle: { color: PALETTE.cinnabar, type: "dashed" } },
      backgroundColor: "#fff8e6",
      borderColor: PALETTE.cinnabar,
      borderWidth: 1,
      textStyle: { color: PALETTE.ink, fontFamily: '"Noto Serif SC", serif' },
    },
    legend: {
      textStyle: { color: PALETTE.ink, fontFamily: '"Noto Serif SC", serif' },
      top: 4,
      icon: "roundRect",
      itemWidth: 14,
      itemHeight: 6,
      data: ["播放", "点赞", "投币", "收藏", "转发"],
    },
    xAxis: {
      type: "category",
      data: xs,
      axisLine: { lineStyle: { color: PALETTE.inkDim } },
      axisLabel: {
        color: PALETTE.inkDim,
        fontSize: 11,
        fontFamily: '"Source Han Mono SC", monospace',
      },
    },
    yAxis: {
      type: "value",
      axisLine: { lineStyle: { color: PALETTE.inkDim } },
      axisLabel: { color: PALETTE.inkDim, fontSize: 11 },
      splitLine: { lineStyle: { color: "rgba(176,138,62,0.25)", type: "dashed" } },
    },
    series: [
      { name: "播放", type: "line", smooth: true, symbolSize: 4, lineStyle: { width: 2 }, itemStyle: { color: PALETTE.ink },      data: data.map((d) => d.play) },
      { name: "点赞", type: "line", smooth: true, symbolSize: 4, lineStyle: { width: 2 }, itemStyle: { color: PALETTE.cinnabar }, data: data.map((d) => d.like) },
      { name: "投币", type: "line", smooth: true, symbolSize: 4, lineStyle: { width: 2 }, itemStyle: { color: PALETTE.celadon },  data: data.map((d) => d.coin) },
      { name: "收藏", type: "line", smooth: true, symbolSize: 4, lineStyle: { width: 2 }, itemStyle: { color: PALETTE.gold },     data: data.map((d) => d.favorite) },
      { name: "转发", type: "line", smooth: true, symbolSize: 4, lineStyle: { width: 2 }, itemStyle: { color: PALETTE.plum },    data: data.map((d) => d.share) },
    ],
  };
}

onMounted(() => {
  if (!chartEl.value) return;
  chart = echarts.init(chartEl.value);
  chart.setOption(buildOption());
  window.addEventListener("resize", resize);
});

onBeforeUnmount(() => {
  window.removeEventListener("resize", resize);
  chart?.dispose();
  chart = null;
});

function resize() { chart?.resize(); }

watch(() => props.snapshots, () => {
  if (chart) chart.setOption(buildOption(), { notMerge: false });
}, { deep: true });
</script>