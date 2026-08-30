<template>
  <!-- 顶部控制栏 -->
  <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 16px;">
    <!-- 1. 搜索框 -->
    <a-auto-complete
      v-model:value="value"
      :options="options"
      style="width: 250px"
      placeholder="请输入指数代码或名称"
      @search="onSearch"
      @select="onSelect"
    />
    <a-button type="primary" @click="confirmCode" :loading="isLoading">确认</a-button>

    <!-- 2. 图表控制区 (右对齐) -->
    <div style="margin-left: auto; display: flex; align-items: center; gap: 16px;">
      
      <!-- 更多指标按钮 -->
      <a-button @click="isIndicatorDrawerVisible = !isIndicatorDrawerVisible">
        指标配置 
        <DownOutlined v-if="!isIndicatorDrawerVisible" />
        <UpOutlined v-if="isIndicatorDrawerVisible" />
      </a-button>

      <!-- 图表类型切换 -->
      <div>
        <span style="margin-right: 8px; font-weight: bold;">模式:</span>
        <a-switch 
            v-model:checked="showKline" 
            checked-children="K线" 
            un-checked-children="折线"
        />
      </div>
    </div>
  </div>

  <!-- 3. 指标设置面板 (统一容器) -->
  <div v-show="isIndicatorDrawerVisible" style="background: #f9f9f9; padding: 16px; border: 1px solid #e8e8e8; border-radius: 4px; margin-bottom: 16px;">
    <!-- 传入 data-sample 供自动禁用不可用指标 (例如换手率) -->
    <IndicatorDrawer 
        v-model="selectedNewIndicators" 
        :is-visible="true"
        :data-sample="chartData && chartData.length > 0 ? chartData[chartData.length - 1] : null" 
    /> 
  </div>

  <!-- 4. 时间范围选择 -->
  <div style="margin-bottom: 16px;">
    <a-radio-group v-model:value="selectedRange" @change="handleRangeChange">
      <a-radio-button value="1M">近1月</a-radio-button>
      <a-radio-button value="3M">近3月</a-radio-button>
      <a-radio-button value="1Y">近1年</a-radio-button>
      <a-radio-button value="All">全部历史</a-radio-button>
    </a-radio-group>
  </div>

  <!-- 5. 图表容器 -->
  <div style="position: relative; width: 100%;">
    <div v-if="isLoading" style="position: absolute; top:0; left:0; width:100%; height:100%; background: rgba(255,255,255,0.8); z-index: 10; display: flex; justify-content: center; align-items: center;">
      <a-spin tip="正在加载指数数据..." />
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
import axios from 'axios';
import dayjs from 'dayjs';
import { DownOutlined, UpOutlined } from '@ant-design/icons-vue';
import IndicatorDrawer from './IndicatorDrawer.vue';

import { 
    useKLineSeries, useMaSeries, useLineSeries,
    generateMacdSeries, generateBollSeries, generateKdjSeries 
} from '../composables/chartSeries.js';

echarts.use([
  CanvasRenderer, TitleComponent, TooltipComponent, LegendComponent, 
  GridComponent, DataZoomComponent, MarkLineComponent,
  CandlestickChart, LineChart, BarChart
]);

const indexList = ref([]); 
const chartData = ref([]); 
const chartRef = ref(null);
let chart = null;

const value = ref('000001'); 
const options = ref([]);
const isLoading = ref(false);
const isIndicatorDrawerVisible = ref(true); 
const showKline = ref(true); 
const selectedRange = ref('3M');
const currentDataZoom = ref(null);

const selectedNewIndicators = ref([
  'ma5', 'ma10', 'ma20',                         
  'macd_diff_12_26', 'macd_dea_12_26', 'macd_bar_12_26'
]);

const yFieldTranslations = {
  close_price: '收盘价', open_price: '开盘价', high_price: '最高价', low_price: '最低价',
  volume: '成交量', turnover: '成交额'
};

const computedVisibleMAs = computed(() => {
    if (!showKline.value) return [];
    return selectedNewIndicators.value.filter(k => /^ma\d+$/.test(k));
});

const { series: klineSeries } = useKLineSeries(chartData, computed(() => ({ show: showKline.value })));
const { series: maSeries } = useMaSeries(chartData, computed(() => ({ 
    visibleMAs: computedVisibleMAs.value, 
    selectedIndicators: selectedNewIndicators.value 
})));
const { series: lineSeries } = useLineSeries(chartData, computed(() => ({ yKey: 'close_price', translations: yFieldTranslations })));

// --- 副图逻辑更新 ---
const getIndicatorGroup = (key) => {
    if (key.startsWith('macd')) {
        const parts = key.split('_');
        if (parts.length >= 3) return `MACD_${parts[parts.length - 2]}_${parts[parts.length - 1]}`;
    }
    if (key.startsWith('kdj')) return 'KDJ';
    if (key.startsWith('boll')) return 'BOLL';
    // [NEW]: 增加 VOL 组逻辑
    if (['volume', 'turnover', 'turnover_rate'].includes(key)) {
        return key.toUpperCase(); // 单独成一个副图，Group名字就叫 VOLUME / TURNOVER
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
        
        // [NEW]: 处理量能指标 (VOLUME, TURNOVER, TURNOVER_RATE)
        if (groupName === 'VOLUME' || groupName === 'TURNOVER' || groupName === 'TURNOVER_RATE') {
            const field = groupName.toLowerCase(); // 'volume', 'turnover', 'turnover_rate'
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

const finalSeries = computed(() => {
    let baseSeries = [];
    if (showKline.value) {
        baseSeries = [...klineSeries.value, ...maSeries.value, ...mainOverlaySeries.value];
    } else {
        baseSeries = [...lineSeries.value, ...maSeries.value, ...mainOverlaySeries.value];
    }
    return [...baseSeries, ...subchartSeries.value];
});

onMounted(async () => {
    try {
        const res = await axios.get('/api/index_list');
        indexList.value = res.data;
    } catch (error) { console.error('加载指数列表失败:', error); }

    nextTick(() => {
        if (chartRef.value) {
            chart = echarts.init(chartRef.value);
            chart.on('datazoom', (params) => {
                if (params.batch && params.batch.length > 0) {
                    currentDataZoom.value = { start: params.batch[0].start, end: params.batch[0].end };
                } else if (params.start !== undefined) {
                    currentDataZoom.value = { start: params.start, end: params.end };
                }
            });
            window.addEventListener('resize', () => chart && chart.resize());
            confirmCode();
        }
    });
});

watch(value, () => console.log('Current Index:', value.value));
watch([finalSeries, showKline], () => { nextTick(() => renderChart()); }, { deep: true });

const onSearch = searchText => {
    if (!searchText) { options.value = []; return; }
    options.value = indexList.value
        .filter(s => s.dm.includes(searchText) || s.mc.includes(searchText))
        .map(s => ({ value: s.dm, label: `${s.dm}｜${s.mc}` }));
};

const onSelect = selectedCode => { value.value = selectedCode; confirmCode(); };
const handleRangeChange = () => { currentDataZoom.value = null; renderChart(); };

const confirmCode = async () => {
    const code = value.value;
    if (!code) return;
    isLoading.value = true;
    try {
        const p1 = axios.get(`/api/query_index_chart_data?code=${code}`);
        const p2 = axios.get(`/api/index_indicators/data?code=${code}`);
        const results = await Promise.allSettled([p1, p2]);
        const chartRes = results[0];
        const indicatorsRes = results[1];

        let baseData = (chartRes.status === 'fulfilled' && Array.isArray(chartRes.value.data)) ? chartRes.value.data : [];
        let indicatorsData = (indicatorsRes.status === 'fulfilled' && Array.isArray(indicatorsRes.value.data)) ? indicatorsRes.value.data : [];

        if (baseData.length > 0 && indicatorsData.length > 0) {
            const indicatorMap = new Map(indicatorsData.map(item => [item.trade_date, item]));
            baseData.forEach(item => {
                const indicators = indicatorMap.get(item.trade_date);
                if (indicators) Object.assign(item, indicators);
            });
        }
        chartData.value = baseData;
        nextTick(() => renderChart());
    } catch (error) {
        console.error('综合请求失败:', error);
        chartData.value = [];
        if (chart) chart.clear();
    } finally {
        isLoading.value = false;
    }
};

const renderChart = () => {
    if (!chart || !chartRef.value || !chartData.value || chartData.value.length === 0) {
        if(chart) chart.clear(); return;
    }

    const selectedIndex = indexList.value.find(index => index.dm === value.value);
    const indexTitle = selectedIndex ? `${selectedIndex.mc} (${selectedIndex.dm})` : value.value;
    const xData = chartData.value.map(d => d.trade_date);

    const numberOfSubcharts = subchartGroups.value.length;
    const grids = [];
    const xAxes = [];
    const yAxes = [];
    
    const baseChartHeight = 400; 
    const subchartHeight = 120;
    const bottomPadding = 60;
    const totalHeight = baseChartHeight + (numberOfSubcharts * subchartHeight) + bottomPadding;
    
    if (chartRef.value) chartRef.value.style.height = `${totalHeight}px`;

    let currentTop = 60;
    const mainGridHeight = baseChartHeight - 60; 
    grids.push({ left: '60px', right: '30px', top: `${currentTop}px`, height: `${mainGridHeight}px` });
    xAxes.push({ type: 'category', data: xData, gridIndex: 0, axisLabel: { show: numberOfSubcharts === 0 } });
    yAxes.push({ type: 'value', scale: true, gridIndex: 0 });
    currentTop += mainGridHeight;

    subchartGroups.value.forEach((groupName, i) => {
        currentTop += 30; 
        const currentGridHeight = subchartHeight - 30;
        grids.push({ left: '60px', right: '30px', top: `${currentTop}px`, height: `${currentGridHeight}px` });
        const isLast = i === numberOfSubcharts - 1;
        xAxes.push({ type: 'category', data: xData, gridIndex: i + 1, axisLabel: { show: isLast } });
        yAxes.push({ 
            type: 'value', scale: true, gridIndex: i + 1, splitNumber: 3,
            name: groupName.replace(/_/g, ' '), nameLocation: 'middle', nameGap: 30
        });
        currentTop += currentGridHeight;
    });

    const allXAxisIndices = Array.from({ length: numberOfSubcharts + 1 }, (_, i) => i);
    let startPercent = 0, endPercent = 100;

    if (currentDataZoom.value) {
        startPercent = currentDataZoom.value.start;
        endPercent = currentDataZoom.value.end;
    } else if (selectedRange.value !== 'All') {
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

    const option = {
        title: { text: indexTitle, left: 'center' },
        tooltip: {
            trigger: 'axis', axisPointer: { type: 'cross', link: [{ xAxisIndex: 'all' }] },
            formatter: (params) => {
                if (!params.length) return '';
                const date = params[0].name;
                const dataIndex = params[0].dataIndex;
                const item = chartData.value[dataIndex];
                let html = `<b>${date}</b><br/>`;
                if (showKline.value && item) {
                     const color = item.close_price >= item.open_price ? '#ef232a' : '#14b143';
                     html += `开: <span style="color:${color}">${item.open_price}</span> 收: <span style="color:${color}">${item.close_price}</span><br/>`;
                     html += `高: <span style="color:${color}">${item.high_price}</span> 低: <span style="color:${color}">${item.low_price}</span><br/>`;
                } else if (item) { html += `收盘价: ${item.close_price}<br/>`; }
                params.forEach(p => {
                    if (p.seriesName !== '日K' && p.seriesName !== '收盘价') {
                        const val = typeof p.value === 'number' ? p.value.toFixed(2) : p.value;
                        html += `${p.seriesName}: ${val}<br/>`;
                    }
                });
                return html;
            }
        },
        axisPointer: { link: { xAxisIndex: 'all' } },
        grid: grids, xAxis: xAxes, yAxis: yAxes,
        dataZoom: [
            { type: 'inside', xAxisIndex: allXAxisIndices, start: startPercent, end: endPercent },
            { type: 'slider', xAxisIndex: allXAxisIndices, bottom: 10, height: 30, start: startPercent, end: endPercent }
        ],
        series: finalSeries.value
    };
    chart.setOption(option, true);
    setTimeout(() => { chart.resize(); }, 0);
};
</script>