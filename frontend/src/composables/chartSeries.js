// composables/chartSeries.js
import { computed } from 'vue';

/**
 * ===================================================================
 * K线图 Series 计算模块
 * ===================================================================
 */
export function useKLineSeries(chartData, config) {
  const series = computed(() => {
    if (!config.value.show || !chartData.value || chartData.value.length === 0) {
      return [];
    }
    return [{
      type: 'candlestick', name: '日K',
      data: chartData.value.map(d => [d.open_price, d.close_price, d.low_price, d.high_price]),
      itemStyle: { 
        color: '#ef232a', color0: '#14b143', 
        borderColor: '#ef232a', borderColor0: '#14b143' 
      }
    }];
  });
  return { series };
}

/**
 * ===================================================================
 * MA & EMA 均线 Series 计算模块 (主图)
 * ===================================================================
 */
export function useMaSeries(chartData, config) {
  const maColors = {
    ma5: '#F2A93B', ma10: '#DA62BF', ma20: '#3884E5',
    ma30: '#47A8A8', ma60: '#666666', ma120: '#8A2BE2', ma250: '#A52A2A',
  };

  const emaColors = {
    ema5: '#C88A2C', ema10: '#B04D9A', ema20: '#2A67B5',
    ema30: '#368787', ema60: '#444444', ema120: '#6A20B0', ema250: '#802020',
  };

  const series = computed(() => {
    if (!chartData.value || chartData.value.length === 0) return [];
    
    const visibleMAs = config.value.visibleMAs || [];
    const selectedIndicators = config.value.selectedIndicators || [];
    
    const allMainLines = [
      ...visibleMAs, 
      ...selectedIndicators.filter(key => key.startsWith('ema'))
    ];

    return allMainLines.map(key => {
      let color;
      let name = key.toUpperCase();
      
      if (key.startsWith('ma')) {
        color = maColors[key] || '#333';
      } else if (key.startsWith('ema')) {
        color = emaColors[key] || '#333';
      }

      return {
        type: 'line', name: name,
        data: chartData.value.map(d => d[key]),
        smooth: true, showSymbol: false,
        lineStyle: { width: 1.5, color: color },
        xAxisIndex: 0, yAxisIndex: 0
      };
    });
  });
  return { series };
}

/**
 * ===================================================================
 * 折线图 (单一指标) Series 计算模块
 * ===================================================================
 */
export function useLineSeries(chartData, config) {
    const series = computed(() => {
        if (!chartData.value || chartData.value.length === 0 || !config.value.yKey) return [];
        const yKey = config.value.yKey;
        const translations = config.value.translations || {};
        const seriesName = translations[yKey] ? `${translations[yKey]} (${yKey})` : yKey;
        
        return [{
            type: 'line', name: seriesName,
            data: chartData.value.map(d => d[yKey])
        }];
    });
    return { series };
}

/**
 * ===================================================================
 * 副图指标生成函数 (Plain Helpers)
 * ===================================================================
 */

// --- MACD 指标生成函数 ---
export function generateMacdSeries(chartData, params, axisIndex) {
    const diffKey = `macd_diff_${params}`;
    const deaKey = `macd_dea_${params}`;
    const barKey = `macd_bar_${params}`;

    if (!chartData || chartData.length === 0 || chartData[0]?.[diffKey] === undefined) {
        console.warn(`MACD data for params ${params} not found.`);
        return [];
    }

    const diffData = chartData.map(d => d[diffKey]);
    const deaData = chartData.map(d => d[deaKey]);
    const barData = chartData.map(d => d[barKey]);
    
    // [MODIFIED]: 恢复四色 "魔改" 版本的 MACD 柱状图逻辑
    const barSeries = {
        name: `BAR(${params.replace(/_/g, ',')})`,
        type: 'bar',
        xAxisIndex: axisIndex,
        yAxisIndex: axisIndex,
        data: barData,
        itemStyle: {
          color: (p) => {
            const currentVal = p.value;
            const prevVal = p.dataIndex > 0 ? barData[p.dataIndex - 1] : null;
            if (currentVal > 0 && (prevVal === null || currentVal >= prevVal)) return '#ef232a'; // 红色：上涨动能增强
            if (currentVal > 0 && prevVal !== null && currentVal < prevVal) return 'pink';      // 粉色：上涨动能减弱
            if (currentVal <= 0 && (prevVal === null || currentVal <= prevVal)) return '#14b143'; // 绿色：下跌动能增强
            if (currentVal <= 0 && prevVal !== null && currentVal > prevVal) return '#AFEEEE';  // 浅绿/青色：下跌动能减弱
            return '#ccc';
          },
        },
    };
    
    return [
        barSeries,
        { name: `DIF(${params.replace(/_/g, ',')})`, type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: diffData, smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#D2691E' } },
        { name: `DEA(${params.replace(/_/g, ',')})`, type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: deaData, smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#47A8A8' } }
    ];
}

// --- BOLL 指标生成函数 ---
export function generateBollSeries(chartData, axisIndex) {
    if (!chartData || chartData.length === 0 || chartData[0]?.boll_mid === undefined) return [];
    return [
        { name: 'BOLL Mid', type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: chartData.map(d => d.boll_mid), smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#666666' } },
        { name: 'BOLL Upper', type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: chartData.map(d => d.boll_upper), smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#3884E5' } },
        { name: 'BOLL Lower', type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: chartData.map(d => d.boll_lower), smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#3884E5' } }
    ];
}

// --- KDJ 指标生成函数 ---
export function generateKdjSeries(chartData, axisIndex) {
    if (!chartData || chartData.length === 0 || chartData[0]?.kdj_k === undefined) return [];
    return [
        { name: 'KDJ K', type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: chartData.map(d => d.kdj_k), smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#F2A93B' } },
        { name: 'KDJ D', type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: chartData.map(d => d.kdj_d), smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#DA62BF' } },
        { name: 'KDJ J', type: 'line', xAxisIndex: axisIndex, yAxisIndex: axisIndex, data: chartData.map(d => d.kdj_j), smooth: true, showSymbol: false, lineStyle: { width: 1.5, color: '#3884E5' } }
    ];
}

export const indicatorColors = {
  ma5: '#F2A93B', ma10: '#DA62BF', ma20: '#3884E5',
  ma30: '#47A8A8', ma60: '#666666', ma120: '#8A2BE2', ma250: '#A52A2A',
  ema5: '#C88A2C', ema10: '#B04D9A', ema20: '#2A67B5',
  ema30: '#368787', ema60: '#444444', ema120: '#6A20B0', ema250: '#802020',
  
  // MACD (通用颜色)
  dif: '#D2691E',
  dea: '#47A8A8',

  // BOLL
  boll_mid: '#666666',
  boll_upper: '#3884E5',
  boll_lower: '#3884E5',

  // KDJ
  kdj_k: '#F2A93B',
  kdj_d: '#DA62BF',
  kdj_j: '#3884E5'
};