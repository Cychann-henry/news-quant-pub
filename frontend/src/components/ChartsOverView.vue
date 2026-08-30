<template>
  <div v-if="!isEmbedded" style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 16px;">
    <a-auto-complete
      v-model:value="value"
      :options="options"
      style="width: 200px"
      placeholder="请输入股票代码或名称"
      @search="onSearch"
      @select="onSelect"
    />
    <a-button type="primary" @click="confirmCode" :loading="isLoading">确认</a-button>

    <a-button @click="openAddToPoolModal" :disabled="!value">
      <DatabaseOutlined /> 加入股票池
    </a-button>
  </div>
  
  <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px; margin-bottom: 16px;">
    <div>
      <span style="margin-right: 8px;">图表类型:</span>
      <a-radio-group v-model:value="chartType">
        <a-radio-button value="candlestick">K线图</a-radio-button>
        <a-radio-button value="line">折线图</a-radio-button>
      </a-radio-group>
    </div>

    <div v-if="chartType === 'candlestick'" style="display: flex; align-items: center; gap: 16px; flex-wrap: wrap;">
       <a-button @click="isIndicatorDrawerVisible = !isIndicatorDrawerVisible">
        指标配置 <DownOutlined v-if="!isIndicatorDrawerVisible" /><UpOutlined v-if="isIndicatorDrawerVisible" />
      </a-button>
      
      <div>
        <span style="margin-right: 8px;">显示日K:</span>
        <a-switch v-model:checked="showKline" />
      </div>
      
      <div v-if="factorList.length > 0" style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; padding: 4px 8px; background: #f5f5f5; border-radius: 4px;">
        <span style="margin-right: 4px; font-weight: bold; color: #666;">量化因子:</span>
        <a-tooltip v-for="name in factorList" :key="name" :title="name">
          <a-switch
            size="small"
            :checked="selectedFactors.includes(name)"
            @change="(checked) => handleFactorToggle(name, checked)"
            :checked-children="name.substring(0, 4)"
            :un-checked-children="name.substring(0, 4)"
          />
        </a-tooltip>
      </div>
      <div v-else style="color: #999; font-size: 12px;">
        (暂无可用因子文件)
      </div>
    </div>

    <div v-if="chartType === 'line'">
      <span style="margin-right: 8px;">指标选择:</span>
      <a-select v-model:value="yKey" style="width: 220px;">
        <a-select-option v-for="field in yFields" :key="field" :value="field">
          {{ yFieldTranslations[field] ? `${yFieldTranslations[field]} (${field})` : field }}
        </a-select-option>
      </a-select>
    </div>

    <div style="display: flex; align-items: center; gap: 12px;">
       <a-switch v-model:checked="showMarkLines" checked-children="显示公告日" un-checked-children="隐藏公告日" />
       <a-switch v-model:checked="showDensity" checked-children="显示密度" un-checked-children="隐藏密度" />
       
       <a-tooltip title="将当前图表复制到剪切板">
         <a-button @click="captureSnapshot">
           <CameraOutlined /> 快照
         </a-button>
       </a-tooltip>
    </div>
  </div>

  <div v-show="showDensity && chartType === 'candlestick'" style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-bottom: 12px;">
    <template v-for="(opts, group) in densitySourceOptions" :key="group">
      <div v-if="opts.length > 1" style="display: flex; align-items: center; gap: 4px;">
        <span style="font-size: 12px; color: #888;">{{ densityGroupLabel(group) }}:</span>
        <a-select
          size="small"
          style="width: 110px;"
          :value="getActiveDensitySource(group)"
          @change="(v) => setDensitySource(group, v)"
        >
          <a-select-option v-for="o in opts" :key="o.value" :value="o.value">{{ o.label }}</a-select-option>
        </a-select>
      </div>
    </template>
  </div>

  <div v-show="isIndicatorDrawerVisible" style="background: #f9f9f9; padding: 16px; border: 1px solid #e8e8e8; border-radius: 4px; margin-bottom: 16px;">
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

  <div ref="chartRef" style="width: 100%; height: 300px;"></div>

  <FinancialReportModal 
    v-model:visible="isFinancialModalVisible"
    :title="modalTitle"
    :financial-data="selectedFinancialData"
    :loading="isReportProcessing"
  />

  <AddToStockPoolModal
    :visible="isAddToPoolModalVisible"
    :stock-code="value"
    @close="isAddToPoolModalVisible = false"
  />
</template>

<script setup>
import { ref, watch, onMounted, computed, nextTick } from 'vue';
import * as echarts from 'echarts/core';
import { CustomChart } from 'echarts/charts';
import { CanvasRenderer } from 'echarts/renderers';
import {
  TitleComponent, TooltipComponent, LegendComponent, GridComponent, DataZoomComponent, MarkLineComponent
} from 'echarts/components';
import { message } from 'ant-design-vue';
import axios from 'axios';
import dayjs from 'dayjs';
import { DatabaseOutlined, DownOutlined, UpOutlined, CameraOutlined } from '@ant-design/icons-vue';
import AddToStockPoolModal from './AddToStockPoolModal.vue';
import IndicatorDrawer from './IndicatorDrawer.vue';
import FinancialReportModal from './FinancialReportModal.vue'; 

import { useKLineSeries, useMaSeries, useLineSeries, generateMacdSeries, generateBollSeries, generateKdjSeries, indicatorColors } from '../composables/chartSeries.js';
import { useFinancialReport } from '../composables/useFinancialReport.js';
import { buildDensitySeries } from '../composables/useDensitySeries.js';

echarts.use([
  CustomChart,
  CanvasRenderer, TitleComponent, TooltipComponent, LegendComponent,
  GridComponent, DataZoomComponent, MarkLineComponent
]);

const props = defineProps({
  stockCode: { type: String, default: '000001' },
  stockName: { type: String, default: '' },
  isEmbedded: { type: Boolean, default: false }
});

const stockList = ref([]);
const chartData = ref([]);
const companyComprehensiveData = ref(null);

const chartRef = ref(null);
let chart = null;

const value = ref(props.stockCode);
const options = ref([]);
const isLoading = ref(false);
const chartType = ref('candlestick');
const showKline = ref(true);
const yKey = ref('turnover_rate');
const showMarkLines = ref(true);
const showDensity = ref(false);
const densitySourceMap = ref({});
const selectedRange = ref('3M');
const isFinancialModalVisible = ref(false); 
const isAddToPoolModalVisible = ref(false);
const currentDataZoom = ref(null);

const isIndicatorDrawerVisible = ref(true); 

const selectedNewIndicators = ref([
  'ma5', 'ma10', 'ma20',                         
  'macd_diff_12_26', 'macd_dea_12_26', 'macd_bar_12_26',
  'macd_diff_24_52', 'macd_dea_24_52', 'macd_bar_24_52',
  'macd_diff_50_200', 'macd_dea_50_200', 'macd_bar_50_200'
]);

// --- [NEW] 因子相关状态 ---
const factorList = ref([]); // 存储从后端 /api/factors/list 获取的因子名
const selectedFactors = ref([]); // 当前选中的因子名
const factorDataMap = ref({}); // 缓存因子数据: { 'factorName': Map<date, value> }

const computedVisibleMAs = computed(() => {
    if (chartType.value !== 'candlestick') return [];
    return selectedNewIndicators.value.filter(k => /^ma\d+$/.test(k));
});

const { processedReport: selectedFinancialData, isProcessing: isReportProcessing, processReportForDate } = useFinancialReport(companyComprehensiveData);

const { series: klineSeries } = useKLineSeries(chartData, computed(() => ({ show: showKline.value })));
const { series: maSeries } = useMaSeries(chartData, computed(() => ({ 
    visibleMAs: computedVisibleMAs.value, 
    selectedIndicators: selectedNewIndicators.value 
})));

const { series: lineSeries } = useLineSeries(chartData, computed(() => ({ yKey: yKey.value, translations: yFieldTranslations })));

// --- [NEW] 因子数据加载逻辑 ---

// 1. 初始化时加载因子列表
const loadFactorList = async () => {
  try {
    const res = await axios.get('/api/factors/list');
    // Backend returns [{key: "name", name: "name", ...}, ...]
    // We map it to simple string names for now, or keep objects if we want more info
    if (Array.isArray(res.data)) {
        factorList.value = res.data.map(item => item.key);
    } else {
        factorList.value = [];
    }
  } catch (e) {
    console.error('Failed to load factor list:', e);
    factorList.value = [];
  }
};

// 2. 切换开关时触发
const handleFactorToggle = async (name, checked) => {
  if (checked) {
    // 选中：添加到列表并加载数据
    if (!selectedFactors.value.includes(name)) {
      selectedFactors.value.push(name);
      await loadFactorDataSingle(name); // 加载数据
    }
  } else {
    // 取消选中：从列表移除
    selectedFactors.value = selectedFactors.value.filter(n => n !== name);
    // 可选：是否要清理 factorDataMap 缓存？为了再次打开快一点，暂时保留。
  }
};

// 3. 加载单个因子的数据 (根据当前股票代码)
const loadFactorDataSingle = async (factorName) => {
  if (!value.value) return;
  try {
    // 请求后端接口获取数据: Use 'key' instead of 'name'
    // Backend returns [{trade_date: "2023-01-01", value: 1.23}, ...]
    const res = await axios.get(`/api/factors/data?code=${value.value}&key=${factorName}`);
    const rawData = Array.isArray(res.data) ? res.data : [];
    
    // 转换为 Map 结构方便按日期查找: Map<trade_date, value>
    const dataMap = new Map();
    rawData.forEach(item => {
      if (item.trade_date && item.value !== null) {
        dataMap.set(item.trade_date, item.value);
      }
    });
    
    // 存入响应式对象
    factorDataMap.value[factorName] = dataMap;
  } catch (e) {
    console.error(`Failed to load factor data for ${factorName}:`, e);
    message.error(`加载因子 ${factorName} 数据失败`);
  }
};

// 4. 批量刷新所有已选中因子的数据 (用于切换股票时)
const refreshSelectedFactors = async () => {
  if (selectedFactors.value.length === 0) return;
  // 并行加载
  await Promise.all(selectedFactors.value.map(name => loadFactorDataSingle(name)));
};


// 副图逻辑更新
const getIndicatorGroup = (key) => {
    if (key.startsWith('macd')) {
        const parts = key.split('_');
        if (parts.length >= 3) return `MACD_${parts[parts.length - 2]}_${parts[parts.length - 1]}`;
    }
    if (key.startsWith('kdj')) return 'KDJ';
    if (key.startsWith('rsi')) return 'RSI';
    if (key.startsWith('boll')) return 'BOLL';
    if (['volume', 'turnover', 'turnover_rate'].includes(key)) {
        return key.toUpperCase(); 
    }
    return null;
};

const subchartGroups = computed(() => {
    const groups = new Set();
    
    // 1. 常规技术指标
    selectedNewIndicators.value.forEach(key => {
        const group = getIndicatorGroup(key);
        if (group && group !== 'BOLL') groups.add(group);
    });
    
    // 2. [NEW] 选中的因子独立占一个副图
    selectedFactors.value.forEach(name => groups.add(`FACTOR_${name}`));
    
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
        
        // 1. [NEW] 处理因子副图
        if (groupName.startsWith('FACTOR_')) {
            const factorName = groupName.replace('FACTOR_', '');
            const dataMap = factorDataMap.value[factorName];
            
            // 对齐数据：遍历主图的时间轴，从 Map 中取值
            const alignedData = chartData.value.map(item => {
                if (!dataMap) return null;
                const val = dataMap.get(item.trade_date);
                return val !== undefined ? val : null;
            });

            return [{
                name: factorName,
                type: 'line',
                xAxisIndex: axisIndex,
                yAxisIndex: axisIndex,
                data: alignedData,
                smooth: true,
                showSymbol: false,
                lineStyle: { width: 1.5 }, // 自动分配颜色
                areaStyle: {
                    opacity: 0.1
                }
            }];
        }

        // 2. 处理量能指标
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

        // 3. 处理 RSI 指标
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
                        color: rsiColors[key]
                    }
                };
            });
        }

        // 4. 处理 MACD 和 KDJ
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

const getDefaultDensitySource = (groupName) => {
    if (groupName === 'main') return 'close_price';
    if (groupName === 'VOLUME') return 'volume';
    if (groupName === 'TURNOVER') return 'turnover';
    if (groupName === 'TURNOVER_RATE') return 'turnover_rate';
    if (groupName.startsWith('MACD_')) {
        const params = groupName.split('_').slice(1).join('_');
        return `macd_diff_${params}`;
    }
    if (groupName === 'RSI') return 'rsi_12';
    if (groupName === 'KDJ') return 'kdj_k';
    return null;
};

const densitySourceOptions = computed(() => {
    const opts = {};
    const mainOptions = [{ value: 'close_price', label: '收盘价' }];
    computedVisibleMAs.value.forEach(k => mainOptions.push({ value: k, label: k.toUpperCase() }));
    selectedNewIndicators.value
        .filter(k => k.startsWith('ema'))
        .forEach(k => {
            if (!mainOptions.some(x => x.value === k)) {
                mainOptions.push({ value: k, label: k.toUpperCase() });
            }
        });
    if (selectedNewIndicators.value.some(k => k.startsWith('boll'))) {
        mainOptions.push({ value: 'boll_mid', label: 'BOLL中轨' });
        mainOptions.push({ value: 'boll_upper', label: 'BOLL上轨' });
        mainOptions.push({ value: 'boll_lower', label: 'BOLL下轨' });
    }
    opts.main = mainOptions;

    subchartGroups.value.forEach(group => {
        if (group.startsWith('MACD_')) {
            const p = group.split('_').slice(1).join('_');
            opts[group] = [
                { value: `macd_diff_${p}`, label: 'DIF' },
                { value: `macd_dea_${p}`, label: 'DEA' },
                { value: `macd_bar_${p}`, label: 'BAR' }
            ];
        } else if (group === 'RSI') {
            const rsiOptions = selectedNewIndicators.value
                .filter(k => k.startsWith('rsi_'))
                .map(k => ({ value: k, label: k.toUpperCase() }));
            opts[group] = rsiOptions.length > 0 ? rsiOptions : [{ value: 'rsi_12', label: 'RSI_12' }];
        } else if (group === 'KDJ') {
            opts[group] = [
                { value: 'kdj_k', label: 'K' },
                { value: 'kdj_d', label: 'D' },
                { value: 'kdj_j', label: 'J' }
            ];
        }
    });
    return opts;
});

const getActiveDensitySource = (groupName) => {
    const options = densitySourceOptions.value[groupName];
    const selected = densitySourceMap.value[groupName];
    if (Array.isArray(options) && options.length > 0) {
        if (options.some(opt => opt.value === selected)) return selected;
        return options[0].value;
    }
    return getDefaultDensitySource(groupName);
};

const setDensitySource = (groupName, value) => {
    densitySourceMap.value = {
        ...densitySourceMap.value,
        [groupName]: value
    };
};

const densityGroupLabel = (groupName) => {
    if (groupName === 'main') return '主图';
    if (groupName.startsWith('FACTOR_')) return groupName.replace('FACTOR_', '');
    return groupName;
};

const getFactorValuesAligned = (rows, factorName) => {
    const dataMap = factorDataMap.value[factorName];
    return rows.map(item => {
        if (!dataMap) return null;
        const val = dataMap.get(item.trade_date);
        return val !== undefined ? val : null;
    });
};

const getDensityValuesForGroup = (groupName, sourceData) => {
    if (!sourceData || sourceData.length === 0) return [];
    if (groupName.startsWith('FACTOR_')) {
        const factorName = groupName.replace('FACTOR_', '');
        return getFactorValuesAligned(sourceData, factorName);
    }

    const field = getActiveDensitySource(groupName);
    if (!field) return [];
    return sourceData.map(item => item[field]);
};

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
  
  if (allSeries.length > 0 && markLineData.value.length > 0 && showMarkLines.value) {
    const mainSeries = allSeries.find(s => s.type === 'candlestick' || (s.xAxisIndex === 0 || s.xAxisIndex === undefined));
    if (mainSeries) {
        mainSeries.markLine = { symbol: 'none', data: markLineData.value };
    }
  }
  return allSeries;
});

const yFields = ref([]);
const yFieldTranslations = {
  close_price: '收盘价', open_price: '开盘价', high_price: '最高价', low_price: '最低价',
  volume: '成交量', turnover: '成交额', turnover_rate: '换手率', price_change_rate: '涨跌幅',
  ma5: 'MA5', ma10: 'MA10', ma20: 'MA20', ma30: 'MA30', ma60: 'MA60', ma120: 'MA120', ma250: 'MA250',
  ema5: 'EMA5', ema10: 'EMA10', ema20: 'EMA20', ema30: 'EMA30', ema60: 'EMA60', ema120: 'EMA120', ema250: 'EMA250',
  boll_mid: 'BOLL中轨', boll_upper: 'BOLL上轨', boll_lower: 'BOLL下轨',
  'macd_diff_12_26': 'DIF(12,26)', 'macd_dea_12_26': 'DEA(12,26)', 'macd_bar_12_26': 'BAR(12,26)',
  'macd_diff_24_52': 'DIF(24,52)', 'macd_dea_24_52': 'DEA(24,52)', 'macd_bar_24_52': 'BAR(24,52)',
  'macd_diff_50_200': 'DIF(50,200)', 'macd_dea_50_200': 'DEA(50,200)', 'macd_bar_50_200': 'BAR(50,200)',
  kdj_k: 'KDJ K', kdj_d: 'KDJ D', kdj_j: 'KDJ J',
  rsi_6: 'RSI 6', rsi_12: 'RSI 12', rsi_24: 'RSI 24', rsi_60: 'RSI 60'
};

onMounted(async () => {
  if (!props.isEmbedded) {
    try {
      const res = await axios.get('/api/stock_list');
      stockList.value = res.data;
    } catch (error) { console.error('初始化加载股票列表失败:', error); }
  }
  chart = echarts.init(chartRef.value);
  chart.on('click', handleChartClick);
  
  chart.on('datazoom', (params) => {
    if (params.batch && params.batch.length > 0) {
      currentDataZoom.value = { start: params.batch[0].start, end: params.batch[0].end, };
    } else if (params.start !== undefined) {
      currentDataZoom.value = { start: params.start, end: params.end };
    }
  });
  
  await loadFactorList(); // [NEW] 加载因子列表
  await confirmCode();
});

// 监听 selectedFactors 的变化，自动重新渲染图表（数据加载在 toggle 中处理了）
watch(selectedFactors, () => {
    nextTick(() => renderChart());
}, { deep: true });

watch(finalSeries, () => renderChart(), { deep: true });
watch(showDensity, () => renderChart());
watch(densitySourceMap, () => renderChart(), { deep: true });
watch([subchartGroups, selectedNewIndicators, computedVisibleMAs], () => {
  if (!showDensity.value) return;
  const nextMap = {};
  ['main', ...subchartGroups.value].forEach(group => {
    nextMap[group] = getActiveDensitySource(group);
  });
  densitySourceMap.value = nextMap;
}, { deep: true, immediate: true });
let densityZoomTimer = null;
watch(currentDataZoom, () => {
  if (!showDensity.value) return;
  clearTimeout(densityZoomTimer);
  densityZoomTimer = setTimeout(() => renderChart(), 200);
}, { deep: true });
watch(() => props.stockCode, (newCode) => {
  if (newCode && newCode !== value.value) {
    value.value = newCode;
    confirmCode();
  }
});

const confirmCode = async () => {
  if (!value.value) return;
  isLoading.value = true;
  try {
    const [chartRes, comprehensiveRes, indicatorsRes] = await Promise.all([
      axios.get(`/api/query_chart_data?code=${value.value}`),
      axios.get(`/api/company_comprehensive_data?code=${value.value}`),
      axios.get(`/api/indicators/data?code=${value.value}`)
    ]);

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
    companyComprehensiveData.value = comprehensiveRes.data;

    if (chartData.value.length > 0) {
      const sample = chartData.value[0] || {};
      yFields.value = Object.keys(sample).filter(key => typeof sample[key] === 'number' && !['id', 'sf'].includes(key));
    }

    // [NEW] 切换股票时，如果当前有选中的因子，重新拉取新股票的因子数据
    await refreshSelectedFactors();

  } catch (error) {
    console.error('[API Debug] Request failed:', error);
    chartData.value = [];
    companyComprehensiveData.value = null;
  } finally {
    isLoading.value = false;
  }
};

const renderChart = () => {
  if (!chart || !chartData.value || chartData.value.length === 0) return;
  const xData = chartData.value.map(d => d.trade_date);
  const selectedStock = stockList.value.find(stock => stock.dm === value.value);
  const stockTitle = selectedStock ? selectedStock.mc : (props.stockName || '未知股票');

  let tooltipFormatter = (params) => {
      if (!params || params.length === 0) return '';
      const dataIndex = params[0].dataIndex;
      const currentDataPoint = chartData.value[dataIndex];
      if (!currentDataPoint) return '';
      
      let html = `<b>${stockTitle}</b><br/>日期: ${currentDataPoint.trade_date}<br/>`;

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
          // [Fix] 因子可能为 null，不显示
          if (value !== null && value !== undefined) {
              html += `${p.seriesName}: <span style="color: ${p.color};">${typeof value === 'number' ? value.toFixed(2) : value}</span><br/>`;
          }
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
  const rowCount = numberOfSubcharts + 1;
  const hasDensity = showDensity.value && chartType.value === 'candlestick';
  const grids = [];
  const xAxes = [];
  const yAxes = [];
  const densitySeries = [];
  
  const totalChartHeight = 500;
  const subchartPixelHeight = 150;
  const totalHeight = totalChartHeight + (numberOfSubcharts > 0 ? (numberOfSubcharts * subchartPixelHeight) : 0);
  const totalLen = chartData.value.length;
  const visStartIdx = Math.max(0, Math.floor((startPercent / 100) * totalLen));
  const visEndIdx = Math.min(totalLen, Math.ceil((endPercent / 100) * totalLen));
  const visibleData = chartData.value.slice(visStartIdx, Math.max(visStartIdx + 1, visEndIdx));
  
  if (chartRef.value) {
      chartRef.value.style.height = `${totalHeight}px`;
  }
  
  let currentTop = 80;
  const rowLayouts = [
    { top: currentTop, height: totalChartHeight - 100, groupName: 'main' }
  ];
  currentTop += (totalChartHeight - 100);

  subchartGroups.value.forEach((groupName) => {
    currentTop += 40;
    rowLayouts.push({ top: currentTop, height: subchartPixelHeight - 40, groupName });
    currentTop += (subchartPixelHeight - 40);
  });

  rowLayouts.forEach((layout, i) => {
    grids.push({
      left: '60px',
      right: hasDensity ? '22%' : '20px',
      top: `${layout.top}px`,
      height: `${layout.height}px`
    });
    xAxes.push({
      type: 'category',
      data: xData,
      gridIndex: i,
      axisLabel: { show: i === numberOfSubcharts }
    });

    let yAxisName = layout.groupName.replace('FACTOR_', '').replace(/_/g, ' ');
    if (yAxisName.length > 8) yAxisName = yAxisName.substring(0, 8) + '..';
    yAxes.push({
      type: 'value',
      scale: true,
      gridIndex: i,
      splitNumber: 3,
      name: i === 0 ? '' : yAxisName,
      nameLocation: 'middle',
      nameGap: 40,
      nameRotate: 90
    });
  });

  if (hasDensity) {
    rowLayouts.forEach((layout, i) => {
      const densityGridIndex = rowCount + i;
      grids.push({
        left: '80%',
        right: '20px',
        top: `${layout.top}px`,
        height: `${layout.height}px`
      });
      xAxes.push({
        type: 'value',
        gridIndex: densityGridIndex,
        min: 0,
        axisLabel: { show: false },
        splitLine: { show: false }
      });
      yAxes.push({
        type: 'value',
        gridIndex: densityGridIndex,
        scale: true,
        axisLabel: { show: false },
        splitLine: { show: false }
      });

      const densityValues = getDensityValuesForGroup(layout.groupName, visibleData);
      densitySeries.push(...buildDensitySeries(densityValues, densityGridIndex, layout.groupName));
    });
  }
  
  const allXAxisIndices = Array.from({ length: rowCount }, (_, i) => i);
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
    title: { text: `${stockTitle} (${value.value})`, left: 'center', top: 10 },
    tooltip: { trigger: 'axis', axisPointer: { type: 'cross', link: [{ xAxisIndex: allXAxisIndices }] }, formatter: tooltipFormatter },
    legend: { 
      data: legendData, 
      top: 40, 
      right: 20 
    },
    axisPointer: { link: { xAxisIndex: allXAxisIndices } },
    grid: grids, xAxis: xAxes, yAxis: yAxes, dataZoom: dataZooms, series: [...finalSeries.value, ...densitySeries],
    backgroundColor: '#ffffff'
  };

  chart.setOption(option, true);
  setTimeout(() => chart.resize(), 0);
};

const captureSnapshot = async () => {
  if (!chart) return;
  try {
    const url = chart.getDataURL({
      type: 'png',
      pixelRatio: 2,
      backgroundColor: '#fff'
    });
    
    const response = await fetch(url);
    const blob = await response.blob();
    
    await navigator.clipboard.write([
      new ClipboardItem({
        [blob.type]: blob
      })
    ]);
    
    message.success('图表快照已复制到剪切板！');
  } catch (error) {
    console.error('Snapshot failed:', error);
    message.error('复制失败，请检查浏览器权限或是否支持此功能。');
  }
};

const onSearch = searchText => {
  if (!searchText) { options.value = []; return; }
  options.value = stockList.value
    .filter(s => s.dm.includes(searchText) || s.mc.includes(searchText))
    .map(s => ({ value: s.dm, label: `${s.dm}｜${s.mc}` }));
};
const onSelect = selectedCode => { value.value = selectedCode; confirmCode(); };
const openAddToPoolModal = () => { if (value.value) isAddToPoolModalVisible.value = true; };

const handleChartClick = (params) => {
  if (params.componentType === 'series' && companyComprehensiveData.value) {
    isFinancialModalVisible.value = true;
    processReportForDate(params.name); 
  }
};
const handleRangeChange = () => {
  currentDataZoom.value = null;
  renderChart();
};

const modalTitle = computed(() => {
  const name = companyComprehensiveData.value?.details?.name || '公司';
  if (isReportProcessing.value) return `${name} - 财务报告加载中...`;
  if (selectedFinancialData.value?.report_date) return `${name} - ${selectedFinancialData.value.report_date} 财务报告`;
  return `${name} - 财务报告`;
});

const markLineData = computed(() => {
  if (!showMarkLines.value || !companyComprehensiveData.value) return [];
  const allPlrq = [];
  const tables = ['balance_sheet', 'income_statement', 'cash_flow_statement', 'financial_ratios'];
  tables.forEach(k => {
    if (companyComprehensiveData.value[k]) {
      companyComprehensiveData.value[k].forEach(r => { if (r.plrq) allPlrq.push({ p: r.plrq, j: r.jzrq || r.date }); });
    }
  });
  const map = new Map(allPlrq.map(i => [i.p, i.j]));
  const lines = [];
  const dates = chartData.value.map(d => d.trade_date);
  if (dates.length === 0) return [];
  map.forEach((j, p) => {
    const date = dates.find(d => new Date(d) >= new Date(p)) || dates[dates.length - 1];
    lines.push({
      xAxis: date, lineStyle: { color: '#999', type: 'dashed' },
      label: { formatter: p.substring(5), position: 'insideStartTop', color: '#666' },
      tooltip: { formatter: `公告日: ${p}<br/>报告期: ${j}` }
    });
  });
  return lines;
});
</script>