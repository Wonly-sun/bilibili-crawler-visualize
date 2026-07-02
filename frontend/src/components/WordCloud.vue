<template>
  <div ref="chartEl" style="width: 100%; height: 340px"></div>
</template>

<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from "vue";
import * as echarts from "echarts";
import "echarts-wordcloud";

const props = defineProps<{
  data: { word: string; weight: number }[];
}>();

// 古籍五色限定调色板
const PALETTE = ["#1f1a17", "#a83232", "#3c5a4f", "#b08a3e", "#6b4f5b"];

const chartEl = ref<HTMLDivElement | null>(null);
let chart: echarts.ECharts | null = null;

function buildOption() {
  return {
    backgroundColor: "transparent",
    tooltip: {
      show: true,
      backgroundColor: "#fff8e6",
      borderColor: "#a83232",
      borderWidth: 1,
      textStyle: { color: "#1f1a17", fontFamily: '"Noto Serif SC", serif' },
    },
    series: [
      {
        type: "wordCloud",
        shape: "circle",
        left: "center",
        top: "center",
        width: "95%",
        height: "95%",
        sizeRange: [14, 56],
        rotationRange: [-30, 30],
        rotationStep: 15,
        gridSize: 8,
        drawOutOfBound: false,
        textStyle: {
          fontFamily: '"Noto Serif SC", "Songti SC", serif',
          fontWeight: "bold",
          color: function () {
            return PALETTE[Math.floor(Math.random() * PALETTE.length)];
          },
        },
        emphasis: { textStyle: { color: "#a83232" } },
        data: props.data.map((d) => ({ name: d.word, value: d.weight })),
      },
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

watch(() => props.data, () => {
  if (chart) chart.setOption(buildOption(), { notMerge: true });
}, { deep: true });
</script>