<template>
  <el-container class="h-screen bg-gray-50 p-6">
    <el-header class="text-center mb-4">
      <h1 class="text-3xl font-bold text-gray-800">线性回归模型 (手动渲染版)</h1>
      <p class="text-gray-500">通过最小二乘法拟合数据点的最佳直线。</p>
    </el-header>
    <el-main>
      <el-row :gutter="20">
        <!-- 左侧控制面板 -->
        <el-col :lg="6" :md="24" class="mb-4 md:mb-0">
          <el-card>
            <div class="font-semibold text-lg border-b pb-3 mb-5">控制面板</div>
            <el-form label-position="top">
              <el-form-item label="数据点数量">
                <el-slider v-model="pointCount" :min="10" :max="200" show-input />
              </el-form-item>
              <el-form-item label="噪声大小">
                <el-slider v-model="noiseLevel" :min="0" :max="50" show-input />
              </el-form-item>
            </el-form>
            <el-space direction="vertical" class="w-full" :size="10">
              <el-button type="primary" :icon="Refresh" @click="generateData" class="w-full">生成新数据</el-button>
              <el-button type="success" :icon="Cpu" @click="calculateRegression" class="w-full" :disabled="points.length === 0">计算回归线</el-button>
              <el-button :icon="Delete" @click="reset" class="w-full">重置</el-button>
            </el-space>
          </el-card>
        </el-col>

        <!-- 右侧可视化区域 -->
        <el-col :lg="18" :md="24">
          <el-space direction="vertical" class="w-full" fill :size="20">
            <el-card>
              <div class="font-semibold text-lg border-b pb-3 mb-5">数据与回归线可视化</div>
              <div ref="chartRef" class="chart"></div>
            </el-card>
            <el-card>
              <el-row :gutter="20">
                <el-col :span="8">
                   <el-statistic title="回归方程">
                    <span class="text-sm md:text-base">y = {{ slope.toFixed(2) }}x + {{ intercept.toFixed(2) }}</span>
                  </el-statistic>
                </el-col>
                <el-col :span="8">
                  <el-statistic title="斜率 (m)" :precision="4" :value="slope" />
                </el-col>
                <el-col :span="8">
                  <el-statistic title="截距 (b)" :precision="4" :value="intercept" />
                </el-col>
              </el-row>
            </el-card>
          </el-space>
        </el-col>
      </el-row>
    </el-main>
  </el-container>
</template>

<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue';
import * as echarts from 'echarts';
import { Refresh, Cpu, Delete } from '@element-plus/icons-vue';

// 1. 响应式状态和 DOM 引用
const pointCount = ref(100);
const noiseLevel = ref(15);
const points = ref([]);
const slope = ref(0);
const intercept = ref(0);
const regressionLine = ref([]);

const chartRef = ref(null);
let chartInstance = null;

// 2. 核心算法方法
const generateData = () => {
  const newPoints = [];
  const trueSlope = 2;
  const trueIntercept = 5;
  for (let i = 0; i < pointCount.value; i++) {
    const x = Math.random() * 10;
    const noise = (Math.random() - 0.5) * noiseLevel.value;
    const y = trueSlope * x + trueIntercept + noise;
    newPoints.push([x, y]);
  }
  points.value = newPoints;
  slope.value = 0;
  intercept.value = 0;
  regressionLine.value = [];
};

const calculateRegression = () => {
  if (points.value.length < 2) return;
  const n = points.value.length;
  let sumX = 0, sumY = 0, sumXY = 0, sumX2 = 0;
  
  points.value.forEach(p => {
    sumX += p[0];
    sumY += p[1];
    sumXY += p[0] * p[1];
    sumX2 += p[0] * p[0];
  });

  const m = (n * sumXY - sumX * sumY) / (n * sumX2 - sumX * sumX);
  const b = (sumY - m * sumX) / n;
  slope.value = m;
  intercept.value = b;

  const xCoords = points.value.map(p => p[0]);
  const minX = Math.min(...xCoords);
  const maxX = Math.max(...xCoords);
  regressionLine.value = [
    [minX, m * minX + b],
    [maxX, m * maxX + b]
  ];
};

const reset = () => {
  points.value = [];
  slope.value = 0;
  intercept.value = 0;
  regressionLine.value = [];
  pointCount.value = 100;
  noiseLevel.value = 15;
};

// 3. ECharts 渲染函数
const renderChart = () => {
  if (!chartInstance) return;
  const option = {
    grid: { top: 40, right: 40, bottom: 40, left: 50 },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    legend: {
      data: ['数据点', '回归线'],
      left: 'center',
    },
    xAxis: { type: 'value', name: 'X' },
    yAxis: { type: 'value', name: 'Y' },
    series: [
      {
        name: '数据点',
        symbolSize: 8,
        data: points.value,
        type: 'scatter',
        itemStyle: { color: '#409EFF' },
      },
      {
        name: '回归线',
        type: 'line',
        showSymbol: false,
        data: regressionLine.value,
        lineStyle: { color: '#F56C6C', width: 3 },
      },
    ],
  };
  chartInstance.setOption(option, true);
};

// --- 热更新修复的关键 ---
// 将 resizeHandler 提取出来，以便在销毁时可以正确移除
const resizeHandler = () => {
  chartInstance?.resize();
};

// 4. Vue 生命周期钩子
onMounted(() => {
  chartInstance = echarts.init(chartRef.value);
  generateData();
  watch([points, regressionLine], renderChart, { deep: true });
  // 添加事件监听
  window.addEventListener('resize', resizeHandler);
});

onBeforeUnmount(() => {
  // 移除事件监听，这是修复热更新问题的关键
  window.removeEventListener('resize', resizeHandler);
  // 销毁 ECharts 实例，防止内存泄漏
  chartInstance?.dispose();
});
</script>

<style scoped>
.chart {
  height: 50vh;
  min-height: 300px;
  width: 100%;
}
</style>

