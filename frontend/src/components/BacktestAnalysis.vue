<template>
  <div class="analysis-container">
    <a-spin :spinning="loading">
      
      <!-- 1. 核心指标卡片 (保持不变) -->
      <a-row :gutter="16" style="margin-bottom: 24px;">
        <a-col :span="6">
          <a-card>
            <a-statistic 
              title="正收益股票占比" 
              :value="data.overview?.positive_ratio || 0" 
              suffix="%" 
              :value-style="{ color: '#cf1322' }"
            >
              <template #prefix><LikeOutlined /></template>
            </a-statistic>
            <div class="card-footer">全市场选股胜率</div>
          </a-card>
        </a-col>
        <a-col :span="6">
          <a-card>
            <a-statistic 
              title="策略平均胜率" 
              :value="data.overview?.avg_win_rate || 0" 
              suffix="%" 
              :value-style="{ color: '#1890ff' }"
            />
            <div class="card-footer">单只股票内的交易胜率均值</div>
          </a-card>
        </a-col>
        <a-col :span="6">
          <a-card>
            <a-statistic 
              title="平均盈亏幅度" 
              :value="data.overview?.avg_return || 0" 
              suffix="%" 
              :value-style="{ color: (data.overview?.avg_return || 0) >= 0 ? '#cf1322' : '#3f8600' }"
            />
            <div class="card-footer">数学期望值 (Expectation)</div>
          </a-card>
        </a-col>
        <a-col :span="6">
          <a-card>
            <a-statistic 
              title="盈亏中位数" 
              :value="data.overview?.median_return || 0" 
              suffix="%" 
            />
            <div class="card-footer">排除极端值后的表现</div>
          </a-card>
        </a-col>
      </a-row>

      <!-- 2. [新增] 核心分析：风格定位四象限 (气泡图) -->
      <a-card title="风格定位四象限 (Win Rate vs Payoff)" style="margin-bottom: 24px;">
        <template #extra>
            <a-radio-group v-model:value="bubbleMetric" button-style="solid" size="small">
                <a-radio-button value="industry">按行业</a-radio-button>
                <a-radio-button value="scale">按规模</a-radio-button>
            </a-radio-group>
        </template>
        <div ref="bubbleChartRef" style="height: 500px;"></div>
        <div style="text-align: center; color: #999; font-size: 12px; margin-top: 10px;">
            X轴: 胜率 | Y轴: 盈亏比 | 气泡大小: 股票数量 | 颜色深浅: 盈亏因子(Profit Factor)
        </div>
      </a-card>

      <!-- 3. 基础分布图表区 -->
      <a-row :gutter="16">
        <a-col :span="12">
          <a-card title="盈亏分布直方图 (Fat Tails Check)" style="margin-bottom: 24px;">
            <div ref="distChartRef" style="height: 300px;"></div>
          </a-card>
        </a-col>
        <a-col :span="12">
          <a-card title="数据提示" style="margin-bottom: 24px;">
             <p><b>右上角 (圣杯区):</b> 高胜率 + 高盈亏比 -> 重仓方向</p>
             <p><b>左上角 (彩票区):</b> 低胜率 + 极高盈亏比 -> 适合小仓博弈</p>
             <p><b>右下角 (陷阱区):</b> 高胜率 + 低盈亏比 -> 赚小亏大，需警惕</p>
             <p><b>左下角 (垃圾区):</b> 双低 -> 直接拉黑</p>
          </a-card>
        </a-col>
      </a-row>

    </a-spin>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, nextTick, computed } from 'vue';
import * as echarts from 'echarts';
import axios from 'axios';
import { LikeOutlined } from '@ant-design/icons-vue';

const props = defineProps({
  strategyName: String
});

const loading = ref(false);
const data = ref({});
const bubbleMetric = ref('industry'); // 控制气泡图显示维度

const distChartRef = ref(null);
const bubbleChartRef = ref(null);

let distChart = null;
let bubbleChart = null;

const fetchAnalysis = async () => {
  if (!props.strategyName) return;
  loading.value = true;
  try {
    const res = await axios.get(`/api/backtest/analysis?strategy_name=${encodeURIComponent(props.strategyName)}`);
    data.value = res.data;
    nextTick(() => {
      renderCharts();
    });
  } catch (e) {
    console.error(e);
  } finally {
    loading.value = false;
  }
};

const renderCharts = () => {
  // 1. 盈亏分布图
  if (distChartRef.value) {
    if (distChart) distChart.dispose();
    distChart = echarts.init(distChartRef.value);
    distChart.setOption({
      tooltip: { trigger: 'axis' },
      grid: { left: '3%', right: '4%', bottom: '3%', containLabel: true },
      xAxis: { type: 'category', data: data.value.distribution.labels, axisLabel: { rotate: 45 } },
      yAxis: { type: 'value', name: '股票数量' },
      series: [{
        data: data.value.distribution.values,
        type: 'bar',
        itemStyle: {
          color: (params) => {
             return params.name.includes('-') ? '#3f8600' : '#cf1322';
          }
        }
      }]
    });
  }
  
  renderBubbleChart();
};

const renderBubbleChart = () => {
    if (!bubbleChartRef.value || !data.value) return;
    if (bubbleChart) bubbleChart.dispose();
    
    bubbleChart = echarts.init(bubbleChartRef.value);
    
    // 选择数据源
    let sourceData = bubbleMetric.value === 'industry' 
        ? data.value.industry_analysis 
        : data.value.scale_analysis;

    if (!sourceData) return;

    // [核心优化 1] 数据排序：按气泡大小(index 2) 降序排列
    // 这样 ECharts 会先画大的，再画小的，小气泡就会浮在上面，不会被遮挡
    sourceData = [...sourceData].sort((a, b) => b[2] - a[2]);

    bubbleChart.setOption({
        tooltip: {
            formatter: function (param) {
                return `
                    <div style="border-bottom: 1px solid rgba(255,255,255,.3); font-weight:bold; padding-bottom: 5px; margin-bottom: 5px;">
                        ${param.data[3]}
                    </div>
                    胜率: ${param.data[0]}%<br/>
                    盈亏比: ${param.data[1]}<br/>
                    盈亏因子(PF): <b>${param.data[4]}</b><br/>
                    样本数: ${param.data[2]}
                `;
            }
        },
        grid: { left: '8%', right: '15%', top: '10%', bottom: '10%' },
        // [核心优化 2] 开启区域缩放 (DataZoom)
        dataZoom: [
            { type: 'inside', xAxisIndex: 0, filterMode: 'filter' }, // 滚轮缩放 X 轴
            { type: 'inside', yAxisIndex: 0, filterMode: 'empty' },  // 滚轮缩放 Y 轴
            { type: 'slider', xAxisIndex: 0, bottom: 10 }            // 底部滑块
        ],
        xAxis: { 
            type: 'value', 
            name: '胜率 (%)', 
            scale: true,
            splitLine: { lineStyle: { type: 'dashed' } }
        },
        yAxis: { 
            type: 'value', 
            name: '盈亏比 (Win/Loss)', 
            scale: true,
            splitLine: { lineStyle: { type: 'dashed' } }
        },
        visualMap: {
            type: 'continuous',
            dimension: 4, 
            min: 0.5,
            max: 2.0,
            inRange: {
                color: ['#3f8600', '#ffd591', '#cf1322'] 
            },
            text: ['高 PF', '低 PF'],
            calculable: true,
            right: 0,
            top: 'center'
        },
        series: [{
            type: 'scatter',
            symbolSize: function (data) {
                const size = Math.sqrt(data[2]) * 3; 
                return Math.max(5, Math.min(size, 60));
            },
            data: sourceData,
            // [核心优化 3] 标签防重叠布局
            labelLayout: {
                hideOverlap: true  // 自动隐藏重叠的标签
            },
            label: {
                show: true,
                formatter: function (param) {
                    return param.data[3]; 
                },
                position: 'top',
                fontSize: 10,
                color: '#666'
            },
            itemStyle: {
                shadowBlur: 10,
                shadowColor: 'rgba(25, 100, 150, 0.5)',
                shadowOffsetY: 5,
                // [核心优化 4] 设置透明度，透过大球看小球
                opacity: 0.7, 
                borderColor: '#fff',
                borderWidth: 1
            },
            markLine: {
                silent: true,
                lineStyle: { color: '#999', type: 'solid', width: 1 },
                data: [
                    { xAxis: 50, label: { formatter: '胜率 50%' } },
                    { yAxis: 1.0, label: { formatter: '盈亏比 1:1' } }
                ]
            }
        }]
    });
}


watch(() => props.strategyName, () => {
  fetchAnalysis();
});

watch(bubbleMetric, () => {
    renderBubbleChart();
});

onMounted(() => {
  fetchAnalysis();
  window.addEventListener('resize', () => {
    distChart?.resize();
    bubbleChart?.resize();
  });
});
</script>

<style scoped>
.card-footer {
  margin-top: 8px;
  color: #8c8c8c;
  font-size: 12px;
}
.analysis-container {
    padding-bottom: 40px;
}
</style>