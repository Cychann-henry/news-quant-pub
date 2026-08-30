<template>
  <!-- 顶部控制栏 -->
  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px; margin-bottom: 16px;">
    <div style="font-weight: bold; font-size: 16px;">
      {{ stockName }} ({{ stockCode }}) - 策略回测详情
    </div>

    <div style="display: flex; align-items: center; gap: 16px;">
       <!-- 复制图表按钮 -->
       <a-tooltip title="复制图表到剪贴板">
         <a-button size="small" @click="copyChartImage">
           <CameraOutlined /> 快照
         </a-button>
       </a-tooltip>

       <a-divider type="vertical" />

       <div v-if="chartType === 'candlestick'" style="display: flex; align-items: center; gap: 16px;">
         <a-button size="small" @click="isIndicatorDrawerVisible = !isIndicatorDrawerVisible">
          指标设置 <DownOutlined v-if="!isIndicatorDrawerVisible" /><UpOutlined v-if="isIndicatorDrawerVisible" />
        </a-button>
        <div>
          <span style="margin-right: 8px;">显示日K:</span>
          <a-switch size="small" v-model:checked="showKline" />
        </div>
        <div>
           <a-switch size="small" v-model:checked="showMarkLines" checked-children="显示公告日" un-checked-children="隐藏公告日" />
        </div>
      </div>
    </div>
  </div>

  <!-- 指标配置面板 -->
  <div v-show="isIndicatorDrawerVisible" style="background: #f9f9f9; padding: 16px; border: 1px solid #e8e8e8; border-radius: 4px; margin-bottom: 16px;">
    <IndicatorDrawer 
      v-model="selectedNewIndicators" 
      :is-visible="true"
      :data-sample="chartData && chartData.length > 0 ? chartData[chartData.length - 1] : null" 
    />
  </div>

  <!-- 图表区域 -->
  <div v-if="isLoading" style="height: 500px; display: flex; justify-content: center; align-items: center;">
    <a-spin tip="正在加载回测数据..." />
  </div>
  <!-- 动态高度容器 -->
  <div v-else ref="chartRef" style="width: 100%; min-height: 500px;"></div>

  <!-- 交易统计摘要 (顶部) - [新增统计项] -->
  <a-descriptions v-if="recordInfo" size="small" bordered :column="6" style="margin-top: 20px; margin-bottom: 20px;">
    <a-descriptions-item label="策略名称" :span="2">
        <a-tag color="blue">{{ recordInfo.strategy_name }}</a-tag>
    </a-descriptions-item>
    
    <a-descriptions-item label="交易次数">
        <b>{{ recordInfo.trade_count }}</b>
    </a-descriptions-item>

    <a-descriptions-item label="胜率">
        <span :style="{ color: statistics.winRate >= 50 ? 'red' : 'green', fontWeight: 'bold' }">
            {{ statistics.winRate.toFixed(1) }}%
        </span>
    </a-descriptions-item>

    <a-descriptions-item label="平均单笔收益">
        <span :style="{ color: statistics.avgReturn >= 0 ? 'red' : 'green', fontWeight: 'bold' }">
            {{ statistics.avgReturn > 0 ? '+' : '' }}{{ statistics.avgReturn.toFixed(2) }}%
        </span>
    </a-descriptions-item>

    <a-descriptions-item label="原子总回报">
      <span :style="{ color: recordInfo.return_rate >= 0 ? 'red' : 'green' }">{{ Number(recordInfo.return_rate).toFixed(2) }}%</span>
    </a-descriptions-item>
  </a-descriptions>

  <!-- 交易流水详表 -->
  <a-table
    v-if="tradeData && tradeData.length > 0"
    :columns="tradeColumns"
    :data-source="tradeData"
    row-key="id"
    size="small"
    :pagination="{ pageSize: 10 }"
    bordered
  >
    <template #bodyCell="{ column, record }">
      <!-- 交易日期 (可跳转) -->
      <template v-if="column.key === 'trade_date'">
        <a style="cursor: pointer; color: #1890ff;" @click="handleJumpToDate(record.trade_date)" title="点击跳转图表并缩放">
          <CalendarOutlined /> {{ record.trade_date }}
        </a>
      </template>

      <!-- 交易类型 -->
      <template v-else-if="column.key === 'trade_type'">
        <a-tag :color="record.trade_type === 'BUY' ? 'red' : 'green'">
          {{ record.trade_type === 'BUY' ? '买入' : '卖出' }}
        </a-tag>
      </template>

      <!-- 价格 -->
      <template v-else-if="column.key === 'price'">
        {{ Number(record.price).toFixed(2) }}
      </template>

      <!-- 盈亏 (仅卖出显示) -->
      <template v-else-if="column.key === 'pnl'">
        <span v-if="record.trade_type === 'SELL'">
          <span v-if="record.pnl !== null" :style="{ color: Number(record.pnl) >= 0 ? 'red' : 'green', fontWeight: 'bold' }">
             {{ (Number(record.pnl) * 100).toFixed(2) }}%
          </span>
          <span v-else style="color:#999; font-size:12px;">(计算中)</span>
        </span>
        <span v-else style="color:#ccc;">--</span>
      </template>

      <!-- 原子风控指标 (MFE/MAE) -->
      <template v-else-if="column.key === 'risk_metrics'">
        <div v-if="record.trade_type === 'SELL' && record.mae !== null">
          <a-tag color="orange">MAE: {{ (Number(record.mae) * 100).toFixed(2) }}%</a-tag>
          <a-tag color="cyan">MFE: +{{ (Number(record.mfe) * 100).toFixed(2) }}%</a-tag>
        </div>
        <span v-else style="color:#ccc;">--</span>
      </template>

      <!-- 持仓周期 -->
      <template v-else-if="column.key === 'duration'">
        <span v-if="record.trade_type === 'SELL' && record.duration">
          {{ record.duration }} Days
        </span>
        <span v-else style="color:#ccc;">--</span>
      </template>

    </template>
  </a-table>

  <!-- 财报模态框 -->
  <FinancialReportModal 
    v-model:visible="isFinancialModalVisible"
    :title="modalTitle"
    :financial-data="selectedFinancialData"
    :loading="isReportProcessing"
    :zIndex="1050"
  />
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted, computed, nextTick } from 'vue';
import * as echarts from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent, MarkLineComponent, MarkPointComponent } from 'echarts/components';
import { CandlestickChart, LineChart, BarChart } from 'echarts/charts';
import axios from 'axios';
import { DownOutlined, UpOutlined, CameraOutlined, CalendarOutlined } from '@ant-design/icons-vue';
import { message } from 'ant-design-vue';
import IndicatorDrawer from './IndicatorDrawer.vue';
import FinancialReportModal from './FinancialReportModal.vue'; 
import { useKLineSeries, useMaSeries, generateMacdSeries, generateBollSeries, generateKdjSeries, indicatorColors } from '../composables/chartSeries.js';
import { useFinancialReport } from '../composables/useFinancialReport.js';

echarts.use([
  CanvasRenderer, TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent, MarkLineComponent, MarkPointComponent,
  CandlestickChart, LineChart, BarChart
]);

const props = defineProps({
  recordId: { type: Number, required: true },
  stockCode: { type: String, default: '' },
});

// --- State ---
const chartRef = ref(null);
let chart = null;
const isLoading = ref(false);
const chartData = ref([]);
const tradeData = ref([]); 
const recordInfo = ref(null); 
const currentDataZoom = ref(null);

// UI State
const chartType = ref('candlestick');
const showKline = ref(true);
const isIndicatorDrawerVisible = ref(false);
const showMarkLines = ref(true);

// Financial Report State
const companyComprehensiveData = ref(null);
const isFinancialModalVisible = ref(false);
const { processedReport: selectedFinancialData, isProcessing: isReportProcessing, processReportForDate } = useFinancialReport(companyComprehensiveData);

const selectedNewIndicators = ref(['ma5', 'ma10', 'ma20', 'macd_diff_12_26', 'macd_dea_12_26', 'macd_bar_12_26']);
const stockName = ref(props.stockCode);

// --- Table Columns Definition ---
const tradeColumns = [
  { title: '日期', dataIndex: 'trade_date', key: 'trade_date', width: 120 },
  { title: '类型', dataIndex: 'trade_type', key: 'trade_type', width: 80 },
  { title: '成交价', dataIndex: 'price', key: 'price', width: 100 },
  { title: '数量', dataIndex: 'size', key: 'size', width: 80 },
  { title: '盈亏幅度', key: 'pnl', width: 120 }, 
  { title: '原子风控指标 (MAE/MFE)', key: 'risk_metrics', width: 250 },
  { title: '持仓周期', key: 'duration', width: 100 },
];

// --- Composables ---

const computedVisibleMAs = computed(() => {
    return selectedNewIndicators.value.filter(k => /^ma\d+$/.test(k));
});

const { series: klineSeries } = useKLineSeries(chartData, computed(() => ({ show: showKline.value })));
const { series: maSeries } = useMaSeries(chartData, computed(() => ({ 
    visibleMAs: computedVisibleMAs.value, 
    selectedIndicators: selectedNewIndicators.value 
})));

// --- 实时统计逻辑 (新增) ---
const statistics = computed(() => {
    const sellTrades = tradeData.value.filter(t => t.trade_type === 'SELL');
    if (sellTrades.length === 0) return { winRate: 0, avgReturn: 0 };

    // 计算胜率 (收益 > 0 的交易占比)
    const wins = sellTrades.filter(t => Number(t.pnl || 0) > 0).length;
    const winRate = (wins / sellTrades.length) * 100;

    // 计算平均单笔收益 (收益率总和 / 交易次数)
    const totalReturn = sellTrades.reduce((sum, t) => sum + Number(t.pnl || 0), 0);
    const avgReturn = (totalReturn / sellTrades.length) * 100;

    return { winRate, avgReturn };
});


// --- 副图逻辑 ---
const getIndicatorGroup = (key) => {
    if (key.startsWith('macd')) {
        const parts = key.split('_');
        if (parts.length >= 3) return `MACD_${parts[parts.length - 2]}_${parts[parts.length - 1]}`;
    }
    if (key.startsWith('kdj')) return 'KDJ';
    
    // [MODIFIED]: 新增 RSI 统一分组逻辑
    if (key.startsWith('rsi')) return 'RSI';

    if (key.startsWith('boll')) return 'BOLL';
    if (['volume', 'turnover', 'turnover_rate'].includes(key)) {
        return key.toUpperCase(); 
    }
    return null;
};

const subchartGroups = computed(() => {
    const groups = new Set();
    selectedNewIndicators.value.forEach(key => {
        const group = getIndicatorGroup(key);
        if (group && group !== 'BOLL') groups.add(group);
    });
    return Array.from(groups);
});

const mainOverlaySeries = computed(() => {
    if (!chartData.value || chartData.value.length === 0) return [];
    const hasBoll = selectedNewIndicators.value.some(key => key.startsWith('boll'));
    if (hasBoll) {
        return generateBollSeries(chartData.value, 0);
    }
    return [];
});

const subchartSeries = computed(() => {
    if (!chartData.value || chartData.value.length === 0) return [];
    return subchartGroups.value.flatMap((groupName, index) => {
        const axisIndex = index + 1; 
        
        if (groupName === 'VOLUME' || groupName === 'TURNOVER' || groupName === 'TURNOVER_RATE') {
            const field = groupName.toLowerCase(); 
            const nameMap = { 'volume': '成交量', 'turnover': '成交额', 'turnover_rate': '换手率' };
            return [{
                name: nameMap[field],
                type: 'bar',
                xAxisIndex: axisIndex,
                yAxisIndex: axisIndex,
                data: chartData.value.map(item => item[field]),
                itemStyle: { color: field === 'turnover_rate' ? '#eb5ebd' : '#5470c6' }
            }];
        }

        // [MODIFIED]: 新增 RSI 绘制逻辑 (同轴多线)
        if (groupName === 'RSI') {
            const rsiKeys = selectedNewIndicators.value.filter(k => k.startsWith('rsi_'));
            return rsiKeys.map(key => {
                const rsiColors = { 'rsi_6': '#ff7f50', 'rsi_12': '#87cefa', 'rsi_24': '#da70d6', 'rsi_60': '#32cd32' };
                const label = key.toUpperCase().replace('_', ' '); 
                return {
                    name: label,
                    type: 'line',
                    xAxisIndex: axisIndex,
                    yAxisIndex: axisIndex,
                    data: chartData.value.map(item => item[key]),
                    showSymbol: false,
                    smooth: true,
                    lineStyle: { 
                        width: 1.5,
                        color: rsiColors[key] || '#999' 
                    }
                };
            });
        }

        const parts = groupName.split('_');
        const indicatorType = parts[0].toLowerCase();
        if (indicatorType === 'macd') {
            const params = parts.slice(1).join('_');
            return generateMacdSeries(chartData.value, params, axisIndex);
        }
        if (indicatorType === 'kdj') return generateKdjSeries(chartData.value, axisIndex);
        return [];
    });
});

const markLineData = computed(() => {
  if (!showMarkLines.value || !companyComprehensiveData.value) return [];
  const allPlrq = [];
  const tables = ['balance_sheet', 'income_statement', 'cash_flow_statement', 'financial_ratios'];
  
  tables.forEach(k => {
    if (companyComprehensiveData.value[k]) {
      companyComprehensiveData.value[k].forEach(r => { 
        if (r.plrq) allPlrq.push({ p: r.plrq, j: r.jzrq || r.date }); 
      });
    }
  });

  const map = new Map(allPlrq.map(i => [i.p, i.j]));
  const lines = [];
  const dates = chartData.value.map(d => d.trade_date);
  if (dates.length === 0) return [];

  map.forEach((j, p) => {
    const date = dates.find(d => new Date(d) >= new Date(p));
    if (date) {
      lines.push({
        xAxis: date, 
        lineStyle: { color: '#999', type: 'dashed' },
        label: { formatter: p.substring(5), position: 'insideStartTop', color: '#666' },
        tooltip: { formatter: `公告日: ${p}<br/>报告期: ${j}` }
      });
    }
  });
  return lines;
});

const tradeMarkPoints = computed(() => {
  if (!tradeData.value || tradeData.value.length === 0) return [];
  
  return tradeData.value.map(trade => {
    const isBuy = trade.trade_type === 'BUY';
    const extraInfoStr = trade.extra_info ? JSON.stringify(trade.extra_info, null, 2) : '无额外信息';
    
    // [优化] 格式化原子风控指标 (如果存在)
    let riskMetricsHtml = '';
    // 必须判空，兼容旧数据
    if (trade.mae != null && trade.mfe != null) {
        const mae = (Number(trade.mae) * 100).toFixed(2);
        const mfe = (Number(trade.mfe) * 100).toFixed(2);
        riskMetricsHtml = `
            <hr style="margin: 5px 0; border:0; border-top:1px solid #eee;"/>
            <div style="background-color: #f6ffed; padding: 4px; border-radius: 4px; border: 1px solid #b7eb8f;">
              <b>📊 原子风控指标:</b><br/>
              <span style="color:#389e0d">MFE (最大有利): +${mfe}%</span><br/>
              <span style="color:#cf1322">MAE (最大不利): ${mae}%</span><br/>
              <span>持仓: ${trade.duration} Bar</span>
            </div>
        `;
    }

    return {
      name: isBuy ? '买入' : '卖出',
      coord: [trade.trade_date, trade.price], 
      value: isBuy ? 'B' : 'S',
      itemStyle: {
        color: isBuy ? '#ef232a' : '#228b22' 
      },
      symbol: isBuy ? 'arrow' : 'pin', 
      symbolRotate: isBuy ? 0 : 180, 
      symbolOffset: isBuy ? [0, 10] : [0, -10], 
      tooltip: {
        formatter: (params) => {
           return `
             <div style="text-align:left;">
               <b>${trade.trade_type} 操作</b><br/>
               日期: ${trade.trade_date}<br/>
               价格: ${Number(trade.price).toFixed(2)}<br/>
               数量: ${trade.size}<br/>
               ${riskMetricsHtml}
               <hr style="margin: 5px 0; border:0; border-top:1px solid #eee;"/>
               <b>策略信号:</b><br/>
               <pre style="font-family:monospace; font-size:10px; margin:0;">${extraInfoStr}</pre>
             </div>
           `
        }
      }
    };
  });
});

const finalSeries = computed(() => {
  const baseKLine = klineSeries.value.find(s => s.type === 'candlestick');
  if (baseKLine) {
    baseKLine.markPoint = {
      data: tradeMarkPoints.value,
      label: { formatter: '{b}', color: '#fff', fontSize: 10 },
      symbolSize: 30 
    };
    
    if (markLineData.value.length > 0) {
      baseKLine.markLine = { 
        symbol: 'none', 
        data: markLineData.value,
        silent: true 
      };
    } else {
      baseKLine.markLine = null;
    }
  }
  return [...klineSeries.value, ...maSeries.value, ...mainOverlaySeries.value, ...subchartSeries.value];
});

// --- Methods ---

const handleJumpToDate = (targetDate) => {
  if (!chart || !chartData.value.length) return;
  const idx = chartData.value.findIndex(item => item.trade_date === targetDate);
  if (idx === -1) {
    message.warn('未在K线数据中找到该日期');
    return;
  }
  
  // 3个月大约60个交易日 (缩放窗口)
  const span = 60;
  const total = chartData.value.length;
  // 尽量让选中的日期在中间
  let startIdx = Math.max(0, idx - Math.floor(span / 2));
  let endIdx = Math.min(total, idx + Math.ceil(span / 2));
  
  // 转换为百分比
  const start = (startIdx / total) * 100;
  const end = (endIdx / total) * 100;
  
  chart.dispatchAction({
    type: 'dataZoom',
    start: start,
    end: end
  });
  
  message.success(`已跳转至 ${targetDate}`);
};

const modalTitle = computed(() => {
  const name = companyComprehensiveData.value?.details?.name || stockName.value || '公司';
  if (isReportProcessing.value) return `${name} - 财务报告加载中...`;
  if (selectedFinancialData.value?.report_date) return `${name} - ${selectedFinancialData.value.report_date} 财务报告`;
  return `${name} - 财务报告`;
});

const copyChartImage = async () => {
  if (!chart) return;
  try {
    const dataUrl = chart.getDataURL({
      type: 'png',
      pixelRatio: 2, 
      backgroundColor: '#fff' 
    });
    const response = await fetch(dataUrl);
    const blob = await response.blob();
    if (navigator.clipboard && navigator.clipboard.write) {
      await navigator.clipboard.write([new ClipboardItem({ [blob.type]: blob })]);
      message.success('图表快照已复制到剪贴板！');
    } else {
      message.warning('当前浏览器不支持直接写入剪贴板图片');
    }
  } catch (err) {
    console.error('复制图片失败:', err);
    message.error('复制图片失败，请重试');
  }
};

const loadData = async () => {
  if (!props.recordId) return;
  isLoading.value = true;
  
  currentDataZoom.value = null;

  if (chart) {
    chart.dispose();
    chart = null;
  }

  try {
    const detailRes = await axios.get(`/api/backtest/detail?record_id=${props.recordId}`);
    recordInfo.value = detailRes.data.record;
    tradeData.value = detailRes.data.trades;
    
    const code = recordInfo.value.stock_code;
    stockName.value = code; 

    // 获取财报数据
    const [chartRes, indicatorsRes, comprehensiveRes] = await Promise.all([
        axios.get(`/api/query_chart_data?code=${code}`),
        axios.get(`/api/indicators/data?code=${code}`),
        axios.get(`/api/company_comprehensive_data?code=${code}`)
    ]);

    companyComprehensiveData.value = comprehensiveRes.data;

    const baseData = Array.isArray(chartRes.data) ? chartRes.data : [];
    const indicatorsData = Array.isArray(indicatorsRes.data) ? indicatorsRes.data : [];

    if (baseData.length > 0 && indicatorsData.length > 0) {
        const indicatorMap = new Map(indicatorsData.map(item => [item.trade_date, item]));
        baseData.forEach(item => {
            const indicators = indicatorMap.get(item.trade_date);
            if (indicators) Object.assign(item, indicators);
        });
    }
    chartData.value = baseData;

  } catch (error) {
    console.error("加载详情失败:", error);
  } finally {
    isLoading.value = false;
    nextTick(() => {
        renderChart();
    });
  }
};

const renderChart = () => {
  if (!chartRef.value || !chartData.value.length) return;
  
  if (!chart) {
      chart = echarts.init(chartRef.value);
      
      // [FIX]: 使用 getZr().on('click') 来捕获整个 Canvas 区域的点击事件
      // 解决了点击蜡烛图空白处（或细线）无法触发的问题
      chart.getZr().on('click', (params) => {
        if (!chart) return;
        const pointInPixel = [params.offsetX, params.offsetY];
        
        // 判断点击点是否在 grid (绘图区域) 内
        if (chart.containPixel('grid', pointInPixel)) {
            // 将像素坐标转换为数据索引 (使用 xAxis index 0)
            const pointInGrid = chart.convertFromPixel({ seriesIndex: 0 }, pointInPixel);
            const xIndex = pointInGrid[0]; // 获取 x 轴索引
            
            // 确保索引有效
            if (xIndex >= 0 && xIndex < chartData.value.length) {
                const dataItem = chartData.value[xIndex];
                if (dataItem) {
                   const date = dataItem.trade_date;
                   console.log('[Chart Click] Selected Date:', date);
                   
                   if (companyComprehensiveData.value) {
                       isFinancialModalVisible.value = true;
                       processReportForDate(date);
                   } else {
                       console.warn('[Chart Click] No financial data available yet.');
                       message.warning('财报数据加载中或不可用');
                   }
                }
            }
        }
      });

      chart.on('datazoom', (params) => {
        if (params.batch && params.batch.length > 0) {
          currentDataZoom.value = { start: params.batch[0].start, end: params.batch[0].end };
        } else if (params.start !== undefined) {
          currentDataZoom.value = { start: params.start, end: params.end };
        }
      });
  }

  const xData = chartData.value.map(d => d.trade_date);
  const numberOfSubcharts = subchartGroups.value.length;
  const grids = [];
  const xAxes = [];
  const yAxes = [];
  
  const mainChartHeight = 400; 
  const subchartHeight = 150;  
  const gap = 40;             
  
  const totalHeight = mainChartHeight + (numberOfSubcharts * subchartHeight) + 80;
  
  if (chartRef.value) {
      chartRef.value.style.height = `${totalHeight}px`;
  }
  
  let currentTop = 40;
  grids.push({ 
      left: '50px', right: '20px', 
      top: `${currentTop}px`, 
      height: `${mainChartHeight}px` 
  });
  xAxes.push({ 
      type: 'category', 
      data: xData, 
      gridIndex: 0, 
      axisLabel: { show: numberOfSubcharts === 0 } 
  });
  yAxes.push({ type: 'value', scale: true, gridIndex: 0 });

  currentTop += mainChartHeight;

  subchartGroups.value.forEach((groupName, i) => {
    currentTop += gap; 
    
    grids.push({ 
        left: '50px', right: '20px', 
        top: `${currentTop}px`, 
        height: `${subchartHeight - gap}px` 
    });
    
    xAxes.push({ 
        type: 'category', 
        data: xData, 
        gridIndex: i + 1, 
        axisLabel: { show: i === numberOfSubcharts - 1 } 
    });
    
    const yAxisName = groupName.replace(/_/g, ' ');
    yAxes.push({ 
        type: 'value', 
        scale: true, 
        gridIndex: i + 1, 
        name: yAxisName, 
        nameLocation: 'middle',
        nameGap: 30,
        splitNumber: 3
    });
    
    currentTop += (subchartHeight - gap);
  });

  const allXAxisIndices = Array.from({ length: numberOfSubcharts + 1 }, (_, i) => i);
  
  let startPercent = 0;
  let endPercent = 100;

  if (currentDataZoom.value) {
      startPercent = currentDataZoom.value.start;
      endPercent = currentDataZoom.value.end;
  } else if (tradeData.value.length > 0) {
      const firstTradeDate = tradeData.value[0].trade_date;
      const lastTradeDate = tradeData.value[tradeData.value.length-1].trade_date;
      const totalDays = chartData.value.length;
      const firstIdx = chartData.value.findIndex(d => d.trade_date === firstTradeDate);
      const lastIdx = chartData.value.findIndex(d => d.trade_date === lastTradeDate);
      
      if (firstIdx !== -1 && lastIdx !== -1) {
          startPercent = Math.max(0, (firstIdx / totalDays) * 100 - 5);
          endPercent = Math.min(100, (lastIdx / totalDays) * 100 + 5);
      }
  }

  const option = {
    // 新增图例配置
    legend: {
      show: true,
      top: 0,
      left: 'center',
      type: 'plain' // 修改为 plain，取消滚动，自动换行
    },
    tooltip: { 
        trigger: 'axis', 
        axisPointer: { type: 'cross', link: [{ xAxisIndex: 'all' }] },
        formatter: (params) => {
            if (!params || params.length === 0) return '';
            const date = params[0].axisValue;
            let html = `<b>${date}</b><br/>`;
            params.forEach(p => {
                if (p.seriesName !== '日K' && p.value !== undefined) {
                    const val = typeof p.value === 'number' ? p.value.toFixed(2) : p.value;
                    html += `<span style="display:inline-block;width:10px;height:10px;background:${p.color};border-radius:50%;margin-right:5px;"></span>${p.seriesName}: ${val}<br/>`;
                }
            });
            return html;
        }
    },
    axisPointer: { link: { xAxisIndex: 'all' } },
    grid: grids, xAxis: xAxes, yAxis: yAxes,
    dataZoom: [
      { 
          type: 'inside', 
          xAxisIndex: allXAxisIndices, 
          start: startPercent, 
          end: endPercent 
      },
      { 
          type: 'slider', 
          xAxisIndex: allXAxisIndices, 
          top: 'bottom', 
          start: startPercent, 
          end: endPercent 
      }
    ],
    series: finalSeries.value
  };

  chart.setOption(option, true); 
  chart.resize(); 
};

const handleResize = () => {
    if (chart) chart.resize();
};

onMounted(() => {
  loadData();
  window.addEventListener('resize', handleResize);
});

onUnmounted(() => {
    window.removeEventListener('resize', handleResize);
    if (chart) chart.dispose();
});

watch(finalSeries, () => {
    nextTick(() => renderChart());
});

watch(() => props.recordId, () => {
    loadData();
});
</script>