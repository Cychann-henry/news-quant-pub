<template>
  <a-modal
    :open="visible"
    :title="title"
    @cancel="handleCancel"
    :width="1200"
    :footer="null"
  >
    <div v-if="!loading && financialData" style="max-height: 70vh; overflow-y: auto;">
      <!-- V4.2 修改: default-active-key -->
      <a-tabs default-active-key="visual_balance_sheet" @change="handleVisualTabChange">
        <a-tab-pane v-for="tab in reportTabs" :key="tab.key" :tab="tab.title">

          <!-- V4.2 新增: 财报图解渲染区域 -->
          <div v-if="tab.key === 'visual_balance_sheet'">
            <a-tabs type="card" @change="handleSubTabChange">
              <!-- 1. 资产负债表 -->
              <a-tab-pane key="balance" tab="资产负债">
                <div v-if="financialData?.balance_sheet?.visual_balance_sheet" class="treemap-container">
                  <div ref="assetsTreemapRef"></div>
                  <div ref="liabilitiesTreemapRef"></div>
                </div>
                <div v-else> <a-empty description="暂无资产负债图解数据" /> </div>
              </a-tab-pane>
              
              <!-- 2. 利润表 -->
              <a-tab-pane key="income" tab="利润表">
                <div v-if="financialData?.income_statement?.visual_income_statement" class="treemap-container">
                  <div ref="incomeTreemapRef" style="width: 50%; height: 450px; min-height: 300px;"></div>
                  <div ref="netIncomeTreemapRef" style="width: 50%; height: 450px; min-height: 300px;"></div>
                </div>
                <div v-else> <a-empty description="暂无利润表图解数据" /> </div>
              </a-tab-pane>

              <!-- 3. 现金流量表 -->
              <a-tab-pane key="cashflow" tab="现金流量表">
                <div v-if="financialData?.cash_flow_statement?.visual_cash_flow_statement" class="treemap-container">
                  <div ref="cashFlowTreemapRef" style="width: 100%; height: 450px; min-height: 300px;"></div>
                </div>
                <div v-else> <a-empty description="暂无现金流量表图解数据" /> </div>
              </a-tab-pane>

            </a-tabs>
          </div>

          <!-- 原有表格渲染逻辑 -->
          <div v-else>
            <div v-if="financialData[tab.key] && Object.keys(financialData[tab.key]).length > 0">
              
              <div v-if="tab.key === 'details' && financialData.details.description" class="company-description">
                <a-divider>公司简介</a-divider>
                <p>{{ financialData.details.description }}</p>
              </div>

              <a-descriptions bordered :column="{ xxl: 4, xl: 3, lg: 3, md: 2, sm: 2, xs: 1 }">
                <template v-for="field in reportStructure[tab.key]" :key="field.key">
                  <a-descriptions-item 
                    v-if="financialData[tab.key][field.key] !== undefined && financialData[tab.key][field.key] !== null" 
                    :label="field.label"
                  >
                    {{ formatNumber(financialData[tab.key][field.key]) }}
                  </a-descriptions-item>
                </template>
              </a-descriptions>
            </div>
            <div v-else>
              <a-empty :description="`暂无 ${tab.title} 数据`" />
            </div>
          </div>
        </a-tab-pane>
      </a-tabs>
    </div>
    <div v-else style="display: flex; justify-content: center; align-items: center; height: 300px;">
      <a-spin size="large" />
    </div>
  </a-modal>
</template>

<script setup>
import { ref, watch, nextTick, onUnmounted } from 'vue';
import * as echarts from 'echarts/core';
import { TreemapChart } from 'echarts/charts';
import { CanvasRenderer } from 'echarts/renderers';
import { TooltipComponent, TitleComponent } from 'echarts/components';
import { reportStructure } from '../config/fieldMappings.js';

// 注册需要的组件 (Treemap 专属)
echarts.use([TreemapChart, CanvasRenderer, TooltipComponent, TitleComponent]);

const props = defineProps({
  visible: { type: Boolean, required: true },
  title: { type: String, default: '财务报告' },
  financialData: { type: Object, default: null },
  loading: { type: Boolean, default: false }
});

const emit = defineEmits(['update:visible']);

const handleCancel = () => {
  emit('update:visible', false);
};

// --- ECharts Refs ---
const assetsTreemapRef = ref(null);
const liabilitiesTreemapRef = ref(null);
const incomeTreemapRef = ref(null);
const netIncomeTreemapRef = ref(null);
const cashFlowTreemapRef = ref(null);

// --- Chart Instances ---
let assetsChart = null;
let liabilitiesChart = null;
let incomeChart = null;
let netIncomeChart = null;
let cashFlowChart = null;

// --- Config ---
const reportTabs = [
  { key: 'visual_balance_sheet', title: '财报图解' },
  { key: 'details', title: '公司详情' }, 
  { key: 'financial_ratios', title: '主要财务指标' },
  { key: 'balance_sheet', title: '资产负债表' }, 
  { key: 'income_statement', title: '利润表' },
  { key: 'cash_flow_statement', title: '现金流量表' }, 
  { key: 'financial_indicators', title: '财务指标' },
  { key: 'capital_structure', title: '公司股本' },
];

// --- Helper Functions ---
const formatNumber = (val) => {
  if (val == null) return '';
  const s = String(val);
  if (/^-?\d+(\.\d+)?$/.test(s)) {
    const p = s.split('.');
    p[0] = p[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return p.join('.');
  }
  return s;
};

// --- ECharts Logic ---

const treemapOption = (title, treeData) => {
  return {
    title: { text: title, left: 'center', top: 5 },
    tooltip: {
      trigger: 'item', 
      formatter: (info) => {
        const { name, value, data } = info;
        if (info.componentType === 'series' && info.seriesType === 'treemap') {
          if (value === undefined || value === null) return '';
          let total = value;
          if (treeData && treeData.value !== undefined && data === treeData) {
            total = treeData.value;
          } else {
             total = treeData ? treeData.value : value;
          }
          const percent = total > 0 ? ((value / total) * 100).toFixed(2) : 0;
          return `${name}<br/>金额: ${formatNumber(value)}<br/>占比: ${percent}%`;
        }
        return '';
      }
    },
    series: [{
      type: 'treemap',
      data: treeData ? [treeData] : [],
      visibleMin: 300,
      leafDepth: 2,
      roam: false, 
      levels: [
        { itemStyle: { borderColor: '#fff', borderWidth: 2, gapWidth: 2 } },
        { itemStyle: { borderColor: '#aaa', borderWidth: 1, gapWidth: 1 } },
      ],
      upperLabel: { show: true, height: 22, formatter: '{b}', color: '#333' },
      breadcrumb: { show: true, top: 30, left: 'center' } 
    }]
  };
};

function initBalanceSheetTreemaps(data) {
  if (!data?.balance_sheet?.visual_balance_sheet) return;
  const { assets_tree, liabilities_equity_tree } = data.balance_sheet.visual_balance_sheet;
  
  if (assetsTreemapRef.value) {
    if (!assetsChart || assetsChart.isDisposed()) assetsChart = echarts.init(assetsTreemapRef.value[0] || assetsTreemapRef.value);
    if (assets_tree) assetsChart.setOption(treemapOption('资产结构', assets_tree), true);
  }

  if (liabilitiesTreemapRef.value) {
    if (!liabilitiesChart || liabilitiesChart.isDisposed()) liabilitiesChart = echarts.init(liabilitiesTreemapRef.value[0] || liabilitiesTreemapRef.value);
    if (liabilities_equity_tree) liabilitiesChart.setOption(treemapOption('负债和权益结构', liabilities_equity_tree), true);
  }
}

function initIncomeTreemaps(data) {
  if (!data?.income_statement?.visual_income_statement) return;
  const { profit_breakdown_tree, net_income_tree } = data.income_statement.visual_income_statement;

  if (incomeTreemapRef.value && (!incomeChart || incomeChart.isDisposed())) {
    incomeChart = echarts.init(incomeTreemapRef.value[0] || incomeTreemapRef.value);
    if (profit_breakdown_tree) incomeChart.setOption(treemapOption('利润构成', profit_breakdown_tree), true);
  }
  
  if (netIncomeTreemapRef.value && (!netIncomeChart || netIncomeChart.isDisposed())) {
    netIncomeChart = echarts.init(netIncomeTreemapRef.value[0] || netIncomeTreemapRef.value);
    if (net_income_tree) netIncomeChart.setOption(treemapOption('净利润', net_income_tree), true);
  }
}

function initCashFlowTreemap(data) {
  if (!data?.cash_flow_statement?.visual_cash_flow_statement) return;
  const { cash_flow_tree } = data.cash_flow_statement.visual_cash_flow_statement;

  if (cashFlowTreemapRef.value && (!cashFlowChart || cashFlowChart.isDisposed())) {
    if (cash_flow_tree) { 
      cashFlowChart = echarts.init(cashFlowTreemapRef.value[0] || cashFlowTreemapRef.value);
      cashFlowChart.setOption(treemapOption('现金流量', cash_flow_tree), true);
    }
  }
}

// 主 Tab 切换
const handleVisualTabChange = (key) => {
    // 可以在这里处理主 Tab 切换逻辑
};

// 子 Tab (Visual Tabs) 切换
const handleSubTabChange = (activeKey) => {
  if (!props.financialData) return;
  nextTick(() => {
    if (activeKey === 'income') {
      initIncomeTreemaps(props.financialData);
    } else if (activeKey === 'cashflow') {
      initCashFlowTreemap(props.financialData);
    }
  });
};

// --- Lifecycle & Watch ---

watch([() => props.visible, () => props.financialData], ([visible, data]) => {
  if (visible && data) {
    nextTick(() => {
      // 默认初始化资产负债表
      initBalanceSheetTreemaps(data);
    });
  } else if (!visible) {
    disposeCharts();
  }
});

const disposeCharts = () => {
  [assetsChart, liabilitiesChart, incomeChart, netIncomeChart, cashFlowChart].forEach(chart => {
    if (chart && !chart.isDisposed()) chart.dispose();
  });
  assetsChart = liabilitiesChart = incomeChart = netIncomeChart = cashFlowChart = null;
};

onUnmounted(() => {
  disposeCharts();
});
</script>

<style scoped>
.treemap-container {
  display: flex;
  flex-wrap: wrap; 
  width: 100%;
}
.treemap-container > div {
  min-width: 300px;
  flex: 1;
  height: 450px;
}
.company-description {
  margin-bottom: 16px;
  padding: 16px;
  background-color: #fafafa;
  border: 1px solid #f0f0f0;
  border-radius: 4px;
}
.company-description p {
  margin: 0;
  line-height: 1.6;
}
:deep(.ant-descriptions-item-label) {
  white-space: normal;
}
:deep(.ant-descriptions-item-content) {
  white-space: nowrap;
}
</style>