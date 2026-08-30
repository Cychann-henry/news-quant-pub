<template>
  <!-- 当作为子组件嵌入时(isEmbedded=true)，隐藏顶部的选择器 -->
  <div v-if="!isEmbedded" style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 16px;">
    <a-auto-complete
      v-model:value="value"
      :options="options"
      style="width: 200px"
      placeholder="请输入ETF代码或名称"
      @search="onSearch"
      @select="onSelect"
    />
    <a-button type="primary" @click="confirmCode" :loading="isLoading">确认</a-button>
  </div>
  
  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px; margin-bottom: 16px;">
    <div>
      <span style="margin-right: 8px;">图表类型:</span>
      <a-radio-group v-model:value="chartType">
        <a-radio-button value="candlestick">K线图</a-radio-button>
        <a-radio-button value="line">折线图</a-radio-button>
      </a-radio-group>
    </div>

    <!-- K线图模式下的控制项 -->
    <div v-if="chartType === 'candlestick'" style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap;">
       <!-- 指标配置按钮 -->
       <a-button @click="isIndicatorDrawerVisible = !isIndicatorDrawerVisible">
        指标配置 <DownOutlined v-if="!isIndicatorDrawerVisible" /><UpOutlined v-if="isIndicatorDrawerVisible" />
      </a-button>
      
      <!-- 日K显示开关 -->
      <div>
        <span style="margin-right: 8px;">显示日K:</span>
        <a-switch v-model:checked="showKline" />
      </div>
    </div>

    <!-- 折线图模式下的指标选择 -->
    <div v-if="chartType === 'line'">
      <span style="margin-right: 8px;">指标选择:</span>
      <a-select v-model:value="yKey" style="width: 220px;">
        <a-select-option v-for="field in yFields" :key="field" :value="field">
          {{ yFieldTranslations[field] ? `${yFieldTranslations[field]} (${field})` : field }}
        </a-select-option>
      </a-select>
    </div>

    <div style="display: flex; align-items: center; gap: 12px;">
       <!-- 快照按钮 -->
       <a-tooltip title="将当前图表复制到剪切板">
         <a-button @click="captureSnapshot">
           <CameraOutlined /> 快照
         </a-button>
       </a-tooltip>
    </div>
  </div>

  <!-- 统一的指标配置面板容器 -->
  <div v-show="isIndicatorDrawerVisible" style="background: #f9f9f9; padding: 16px; border: 1px solid #e8e8e8; border-radius: 4px; margin-bottom: 16px;">
    <!-- 传入 data-sample 进行数据驱动的可用性检查 -->
    <IndicatorDrawer 
      v-model="selectedNewIndicators" 
      :is-visible="true" 
      :data-sample="chartData && chartData.length > 0 ? chartData[chartData.length - 1] : null"
    />
  </div>

  <div style="margin-bottom: 16px; margin-top: 16px;">
    <a-radio-group v-model:value="selectedRange" @change="handleRangeChange">
      <a-radio-button value="1M">近1月</a-radio-button>
      <a-radio-button value="3M">近3月</a-radio-button>
      <a-radio-button value="1Y">近1年</a-radio-button>
      <a-radio-button value="All">全部历史</a-radio-button>
    </a-radio-group>
  </div>

  <!-- 图表容器 -->
  <div style="position: relative; width: 100%;">
    <div v-if="isLoading" style="position: absolute; top:0; left:0; width:100%; height:100%; background: rgba(255,255,255,0.8); z-index: 10; display: flex; justify-content: center; align-items: center;">
      <a-spin tip="正在加载ETF数据..." />
    </div>
    <div ref="chartRef" style="width: 100%; height: 500px;"></div>
  </div>

</template>

<script setup>
import { ref, watch, onMounted, computed, nextTick } from 'vue';
import * as echarts from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';
import {
  TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent, MarkLineComponent
} from 'echarts/components';
import { CandlestickChart, LineChart, BarChart } from 'echarts/charts';
import { message } from 'ant-design-vue';

echarts.use([
  CanvasRenderer, TitleComponent, TooltipComponent, LegendComponent,
  GridComponent, DataZoomComponent, MarkLineComponent,
  CandlestickChart, LineChart, BarChart
]);

import axios from 'axios';
import dayjs from 'dayjs';
import { DownOutlined, UpOutlined, CameraOutlined } from '@ant-design/icons-vue';
import IndicatorDrawer from './IndicatorDrawer.vue';

import { useKLineSeries, useMaSeries, useLineSeries, generateMacdSeries, generateBollSeries, generateKdjSeries, indicatorColors } from '../composables/chartSeries.js';

const props = defineProps({
  etfCode: { type: String, default: '510300' }, // 默认沪深300ETF
  etfName: { type: String, default: '' },
  isEmbedded: { type: Boolean, default: false }
});

const etfList = ref([]);
const chartData = ref([]);

const chartRef = ref(null);
let chart = null;

const value = ref(props.etfCode);
const options = ref([]);
const isLoading = ref(false);
const chartType = ref('candlestick');
const showKline = ref(true);
const yKey = ref('turnover_rate');
const selectedRange = ref('3M');
const currentDataZoom = ref(null);

const isIndicatorDrawerVisible = ref(true); 

// 默认选中的指标
const selectedNewIndicators = ref([
  'ma5', 'ma10', 'ma20',                         
  'macd_diff_12_26', 'macd_dea_12_26', 'macd_bar_12_26'
]);

const computedVisibleMAs = computed(() => {
    if (chartType.value !== 'candlestick') return [];
    return selectedNewIndicators.value.filter(k => /^ma\d+$/.test(k));
});

const { series: klineSeries } = useKLineSeries(chartData, computed(() => ({ show: showKline.value })));
const { series: maSeries } = useMaSeries(chartData, computed(() => ({ 
    visibleMAs: computedVisibleMAs.value, 
    selectedIndicators: selectedNewIndicators.value 
})));

const { series: lineSeries } = useLineSeries(chartData, computed(() => ({ yKey: yKey.value, translations: yFieldTranslations })));

// --- 副图逻辑 ---
const getIndicatorGroup = (key) => {
    // 1. MACD
    if (key.startsWith('macd')) {
        const parts = key.split('_');
        if (parts.length >= 3) return `MACD_${parts[parts.length - 2]}_${parts[parts.length - 1]}`;
    }
    // 2. KDJ
    if (key.startsWith('kdj')) return 'KDJ';
    
    // 3. RSI
    if (key.startsWith('rsi')) return 'RSI';

    // 4. BOLL (主图)
    if (key.startsWith('boll')) return 'BOLL';
    
    // 5. VOL: 量能指标
    // ETF的字段与股票类似: volume, turnover, turnover_rate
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
    if (hasBoll) return generateBollSeries(chartData.value, 0);
    return [];
});

const subchartSeries = computed(() => {
    if (!chartData.value || chartData.value.length === 0) return [];
    
    return subchartGroups.value.flatMap((groupName, index) => {
        const axisIndex = index + 1;
        
        // 1. 处理量能指标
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

        // 2. 处理 RSI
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
                    lineStyle: { width: 1.5, color: rsiColors[key] }
                };
            });
        }

        // 3. 处理 MACD 和 KDJ
        const parts = groupName.split('_');
        const indicatorType = parts[0].toLowerCase();
        
        if (indicatorType === 'macd') {
            const params = parts.slice(1).join('_');
            return generateMacdSeries(chartData.value, params, axisIndex);
        }
        if (indicatorType === 'kdj') {
            return generateKdjSeries(chartData.value, axisIndex);
        }
        return [];
    });
});

const finalSeries = computed(() => {
  let allSeries = [];
  if (chartType.value === 'candlestick') {
    allSeries = [
        ...klineSeries.value, 
        ...maSeries.value, 
        ...mainOverlaySeries.value, 
        ...subchartSeries.value,
    ];
  } else {
    allSeries = [...lineSeries.value];
  }
  return allSeries;
});

const yFields = ref([]);
const yFieldTranslations = {
  close_price: '收盘价', open_price: '开盘价', high_price: '最高价', low_price: '最低价',
  volume: '成交量', turnover: '成交额', turnover_rate: '换手率',
  ma5: 'MA5', ma10: 'MA10', ma20: 'MA20', ma30: 'MA30', ma60: 'MA60', ma120: 'MA120', ma250: 'MA250',
  boll_mid: 'BOLL中轨', boll_upper: 'BOLL上轨', boll_lower: 'BOLL下轨',
  'macd_diff_12_26': 'DIF(12,26)', 'macd_dea_12_26': 'DEA(12,26)', 'macd_bar_12_26': 'BAR(12,26)',
  kdj_k: 'KDJ K', kdj_d: 'KDJ D', kdj_j: 'KDJ J',
  rsi_6: 'RSI 6', rsi_12: 'RSI 12', rsi_24: 'RSI 24', rsi_60: 'RSI 60'
};

onMounted(async () => {
  if (!props.isEmbedded) {
    try {
      // 获取 ETF 列表
      const res = await axios.get('/api/etf/list');
      etfList.value = res.data;
    } catch (error) { console.error('初始化加载ETF列表失败:', error); }
  }
  chart = echarts.init(chartRef.value);
  
  chart.on('datazoom', (params) => {
    if (params.batch && params.batch.length > 0) {
      currentDataZoom.value = { start: params.batch[0].start, end: params.batch[0].end, };
    } else if (params.start !== undefined) {
      currentDataZoom.value = { start: params.start, end: params.end };
    }
  });
  await confirmCode();
});

watch(finalSeries, () => renderChart(), { deep: true });
watch(() => props.etfCode, (newCode) => {
  if (newCode && newCode !== value.value) {
    value.value = newCode;
    confirmCode();
  }
});

const confirmCode = async () => {
  if (!value.value) return;
  isLoading.value = true;
  try {
    // 调用 ETF 专用接口
    const [chartRes, indicatorsRes] = await Promise.all([
      axios.get(`/api/etf/chart_data?code=${value.value}`),
      axios.get(`/api/etf/indicators/data?code=${value.value}`)
    ]);

    const baseData = Array.isArray(chartRes.data) ? chartRes.data : [];
    const indicatorsData = Array.isArray(indicatorsRes.data) ? indicatorsRes.data : [];
    
    // 合并数据
    // 注意: ETF 的 turnover_rate 已经在 baseData (FundETFDaily) 中
    // 指标数据只包含 MA, MACD, KDJ, RSI, BOLL 等技术指标
    if (baseData.length > 0 && indicatorsData.length > 0) {
        const indicatorMap = new Map(indicatorsData.map(item => [item.trade_date, item]));
        baseData.forEach(item => {
            const indicators = indicatorMap.get(item.trade_date);
            if (indicators) {
                Object.assign(item, indicators);
            }
        });
    }
    chartData.value = baseData;

    if (chartData.value.length > 0) {
      const sample = chartData.value[0] || {};
      // 过滤出数值类型的字段供 Y轴 选择
      yFields.value = Object.keys(sample).filter(key => typeof sample[key] === 'number' && !['id'].includes(key));
    }
  } catch (error) {
    console.error('[API Debug] Request failed:', error);
    chartData.value = [];
  } finally {
    isLoading.value = false;
  }
};

const renderChart = () => {
  if (!chart || !chartData.value || chartData.value.length === 0) return;
  const xData = chartData.value.map(d => d.trade_date);
  const selectedEtf = etfList.value.find(etf => etf.code === value.value);
  const etfTitle = selectedEtf ? selectedEtf.name : (props.etfName || 'ETF');

  let tooltipFormatter = (params) => {
      if (!params || params.length === 0) return '';
      const dataIndex = params[0].dataIndex;
      const currentDataPoint = chartData.value[dataIndex];
      if (!currentDataPoint) return '';
      
      let html = `<b>${etfTitle}</b><br/>日期: ${currentDataPoint.trade_date}<br/>`;

      if (chartType.value === 'candlestick') {
          const candlestickParam = params.find(p => p.seriesType === 'candlestick');
          if (candlestickParam) {
            const d = candlestickParam.value;
            const color = d[1] >= d[0] ? '#ef232a' : '#14b143';
            html += `开: <span style="color: ${color};">${d[1]}</span> 收: <span style="color: ${color};">${d[2]}</span><br/>`;
            html += `低: <span style="color: ${color};">${d[3]}</span> 高: <span style="color: ${color};">${d[4]}</span><br/>`;
          }
      }
      
      params.forEach(p => { 
        if ((p.seriesType === 'line' || p.seriesType === 'bar') && p.seriesName !== '日K') {
          const value = p.value;
          html += `${p.seriesName}: <span style="color: ${p.color};">${typeof value === 'number' ? value.toFixed(3) : value}</span><br/>`;
        }
      });
      return html;
  };

  let startPercent = 0, endPercent = 100;
  if (currentDataZoom.value) {
    startPercent = currentDataZoom.value.start;
    endPercent = currentDataZoom.value.end;
  } 
  else if (chartData.value.length > 0 && selectedRange.value !== 'All') {
    const lastDate = dayjs(chartData.value[chartData.value.length - 1].trade_date);
    let targetStartDate;
    switch (selectedRange.value) {
      case '1M': targetStartDate = lastDate.subtract(1, 'month'); break;
      case '3M': targetStartDate = lastDate.subtract(3, 'month'); break;
      case '1Y': targetStartDate = lastDate.subtract(1, 'year'); break;
    }
    if (targetStartDate) {
      let startIndex = chartData.value.findIndex(item => dayjs(item.trade_date).isAfter(targetStartDate));
      if (startIndex === -1) startIndex = 0;
      startPercent = (startIndex / chartData.value.length) * 100;
    }
  }
  
  const numberOfSubcharts = subchartGroups.value.length;
  const grids = [];
  const xAxes = [];
  const yAxes = [];
  
  const totalChartHeight = 500;
  const subchartPixelHeight = 150;
  const totalHeight = totalChartHeight + (numberOfSubcharts > 0 ? (numberOfSubcharts * subchartPixelHeight) : 0);
  
  if (chartRef.value) {
      chartRef.value.style.height = `${totalHeight}px`;
  }
  
  let currentTop = 80;
  grids.push({ left: '60px', right: '20px', top: `${currentTop}px`, height: `${totalChartHeight - 100}px` });
  xAxes.push({ type: 'category', data: xData, gridIndex: 0, axisLabel: { show: numberOfSubcharts === 0 } });
  yAxes.push({ type: 'value', scale: true, gridIndex: 0 });

  currentTop += (totalChartHeight - 100);

  subchartGroups.value.forEach((groupName, i) => {
    currentTop += 40;
    grids.push({ left: '60px', right: '20px', top: `${currentTop}px`, height: `${subchartPixelHeight - 40}px` });
    xAxes.push({ type: 'category', data: xData, gridIndex: i + 1, axisLabel: { show: i === numberOfSubcharts - 1 } });
    const yAxisName = groupName.replace(/_/g, ' ');
    yAxes.push({ 
        type: 'value', scale: true, gridIndex: i + 1, splitNumber: 3,
        name: yAxisName, nameLocation: 'middle', nameGap: 35, nameRotate: 0
    });
    currentTop += (subchartPixelHeight - 40);
  });
  
  const allXAxisIndices = Array.from({ length: numberOfSubcharts + 1 }, (_, i) => i);
  const dataZooms = [
    { 
      type: 'inside', 
      start: startPercent, 
      end: endPercent, 
      xAxisIndex: allXAxisIndices
    },
    { type: 'slider', start: startPercent, end: endPercent, xAxisIndex: allXAxisIndices, top: 'bottom' }
  ];

  const legendData = finalSeries.value
    .filter(s => s.name !== '日K')
    .map(s => {
      const color = s.lineStyle?.color || s.itemStyle?.color || indicatorColors[s.name.toLowerCase().replace(/[\(\),]/g, '_')] || '#ccc';
      return {
        name: s.name,
        itemStyle: { color: color }
      };
    });
  
  const option = {
    title: { text: `${etfTitle} (${value.value})`, left: 'center', top: 10 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross', link: [{ xAxisIndex: 'all' }] }, formatter: tooltipFormatter },
    legend: { 
      data: legendData, 
      top: 40, 
      right: 20 
    },
    axisPointer: { link: { xAxisIndex: 'all' } },
    grid: grids, xAxis: xAxes, yAxis: yAxes, dataZoom: dataZooms, series: finalSeries.value,
    backgroundColor: '#ffffff'
  };

  chart.setOption(option, true);
  setTimeout(() => chart.resize(), 0);
};

const captureSnapshot = async () => {
  if (!chart) return;
  try {
    const url = chart.getDataURL({ type: 'png', pixelRatio: 2, backgroundColor: '#fff' });
    const response = await fetch(url);
    const blob = await response.blob();
    await navigator.clipboard.write([ new ClipboardItem({ [blob.type]: blob }) ]);
    message.success('图表快照已复制到剪切板！');
  } catch (error) {
    console.error('Snapshot failed:', error);
    message.error('复制失败，请检查浏览器权限。');
  }
};

const onSearch = searchText => {
  if (!searchText) { options.value = []; return; }
  options.value = etfList.value
    .filter(s => s.code.includes(searchText) || s.name.includes(searchText))
    .map(s => ({ value: s.code, label: `${s.code}｜${s.name}` }));
};
const onSelect = selectedCode => { value.value = selectedCode; confirmCode(); };
const handleRangeChange = () => {
  currentDataZoom.value = null;
  renderChart();
};
</script>