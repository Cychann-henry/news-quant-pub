<template>
  <div style="padding: 24px; height: 100%; box-sizing: border-box;">
    <a-row :gutter="24" style="height: 100%;">
      
      <!-- 左侧：策略选择栏 -->
      <a-col :span="6" style="height: 100%; display: flex; flex-direction: column;">
        <a-card title="策略因子库" class="strategy-list-card" :bordered="false">
          <div class="strategy-list">
            <div 
              v-for="strat in strategies" 
              :key="strat.key"
              class="strategy-item"
              :class="{ active: currentStrategy === strat.key }"
              @click="selectStrategy(strat.key)"
            >
              <div class="strat-name">{{ strat.name }}</div>
              <div class="strat-desc">{{ strat.description }}</div>
              <RightOutlined class="arrow-icon" />
            </div>
          </div>
        </a-card>
      </a-col>

      <!-- 右侧：结果展示栏 -->
      <a-col :span="18" style="height: 100%;">
        <a-card :bordered="false" style="height: 100%; display: flex; flex-direction: column;" :bodyStyle="{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }">
          
          <!-- 顶部工具栏 -->
          <div style="margin-bottom: 16px; display: flex; justify-content: space-between; align-items: center;">
            <div>
              <h3 style="margin: 0; display: inline-block; margin-right: 12px;">
                {{ currentStrategyInfo?.name || '请选择策略' }}
              </h3>
              <a-tag color="blue" v-if="dataDate">数据日期: {{ dataDate }}</a-tag>
            </div>
            <div style="display: flex; align-items: center; gap: 8px;">
              <a-date-picker
                v-model:value="selectedDate"
                :disabled-date="d => d > dayjs()"
                placeholder="选择日期"
                style="width: 130px"
              />
              <a-button type="primary" @click="runStrategy" :loading="loading" :disabled="!currentStrategy">
                <ReloadOutlined /> 执行扫描
              </a-button>
            </div>
          </div>

          <!-- 说明区域 -->
          <a-alert 
            v-if="currentStrategyInfo" 
            :message="currentStrategyInfo.description" 
            type="info" 
            show-icon 
            style="margin-bottom: 16px;" 
          />

          <!-- 表格 -->
          <div style="flex: 1; overflow: auto;">
             <a-table 
              :columns="columns" 
              :data-source="tableData" 
              :loading="loading"
              row-key="stock_code"
              :pagination="{ pageSize: 50 }"
              size="middle"
              :scroll="{ y: 600 }"
            >
              <template #bodyCell="{ column, record }">
                <!-- 股票代码 (点击打开抽屉) -->
                <template v-if="column.key === 'stock_code'">
                  <a @click="viewDetail(record)"><b>{{ record.stock_code }}</b></a>
                </template>
                
                <!-- 信号详情 -->
                <template v-else-if="column.key === 'info'">
                   <span style="color: #666; font-size: 13px;">{{ record.info }}</span>
                </template>

                <!-- RSI 高亮 -->
                <template v-else-if="column.key === 'rsi_60'">
                  <span :style="{ color: record.rsi_60 < 30 ? 'green' : (record.rsi_60 > 70 ? 'red' : 'inherit') }">
                    {{ record.rsi_60?.toFixed(1) }}
                  </span>
                </template>

                <!-- 操作 -->
                <template v-else-if="column.key === 'action'">
                   <a-button type="link" size="small" @click="viewDetail(record)">
                     <LineChartOutlined /> 查看图表
                   </a-button>
                </template>
              </template>
            </a-table>
          </div>
          
          <div style="margin-top: 10px; color: #999; text-align: right;">
            共找到 {{ tableData.length }} 只符合条件的标的
          </div>

        </a-card>
      </a-col>
    </a-row>

    <!-- [NEW] 详情抽屉：内嵌 ChartsOverView -->
    <a-drawer
      v-model:visible="isDetailVisible"
      :title="detailTitle"
      width="85%"
      placement="right"
      :destroyOnClose="true"
      :bodyStyle="{ padding: '0px' }" 
    >
      <ChartsOverView 
        v-if="currentStockCode" 
        :stock-code="currentStockCode" 
        :stock-name="currentStockName"
        :is-embedded="true" 
      />
    </a-drawer>

  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue';
import axios from 'axios';
import { RightOutlined, ReloadOutlined, LineChartOutlined } from '@ant-design/icons-vue';
import { message } from 'ant-design-vue';
import dayjs from 'dayjs';
// 引入通用图表组件
import ChartsOverView from './ChartsOverView.vue';

const loading = ref(false);
const strategies = ref([]);
const currentStrategy = ref(null);
const tableData = ref([]);
const dataDate = ref('');
const selectedDate = ref(null);

// 详情抽屉状态
const isDetailVisible = ref(false);
const currentStockCode = ref('');
const currentStockName = ref('');

// 计算属性：当前选中的策略信息
const currentStrategyInfo = computed(() => {
  return strategies.value.find(s => s.key === currentStrategy.value);
});

const detailTitle = computed(() => {
  return `${currentStockName.value} (${currentStockCode.value}) - 行情分析`;
});

// 列定义
const columns = [
  { title: '代码', dataIndex: 'stock_code', key: 'stock_code', width: 90 },
  { title: '名称', dataIndex: 'mc', key: 'mc', width: 100 },
  { title: '信号类型', dataIndex: 'signal_name', width: 120 },
  { title: '信号详情/理由', dataIndex: 'info', key: 'info' },
  { title: 'RSI(60)', dataIndex: 'rsi_60', key: 'rsi_60', width: 90, align: 'right' },
  { title: '当前价', dataIndex: 'close_price', width: 100, align: 'right', customRender: ({text}) => text ? text.toFixed(2) : '-' },
  { title: '操作', key: 'action', width: 100, align: 'center' }
];

// 1. 加载策略列表
const loadStrategies = async () => {
  try {
    const res = await axios.get('/api/scanner/strategies');
    strategies.value = res.data;
    if (strategies.value.length > 0) {
      currentStrategy.value = strategies.value[0].key; // 默认选中第一个
    }
  } catch (error) {
    message.error('加载策略列表失败');
  }
};

// 2. 切换策略
const selectStrategy = (key) => {
  currentStrategy.value = key;
  tableData.value = [];
  dataDate.value = '';
};

// 3. 执行扫描
const runStrategy = async () => {
  if (!currentStrategy.value) return;

  loading.value = true;
  tableData.value = [];

  try {
    const res = await axios.post('/api/scanner/run_strategy', {
      strategy_key: currentStrategy.value,
      date: selectedDate.value ? dayjs(selectedDate.value).format('YYYY-MM-DD') : undefined
    });

    if (res.data) {
      tableData.value = res.data.data;
      dataDate.value = res.data.date;
      message.success(`扫描完成，找到 ${res.data.count} 个结果`);
    }
  } catch (error) {
    console.error(error);
    message.error('策略执行出错或超时');
  } finally {
    loading.value = false;
  }
};

// 4. [MODIFIED] 打开详情抽屉
const viewDetail = (record) => {
  currentStockCode.value = record.stock_code;
  currentStockName.value = record.mc;
  isDetailVisible.value = true;
};

onMounted(async () => {
  await loadStrategies();
  // 默认加载最新日期
  selectedDate.value = dayjs(); // 或 dayjs(dataDate.value) 如果你想用后端返回的日期
});
</script>

<style scoped>
.strategy-list-card {
  height: 100%;
  display: flex;
  flex-direction: column;
}
:deep(.ant-card-body) {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.strategy-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.strategy-item {
  padding: 12px;
  border-radius: 6px;
  border: 1px solid #f0f0f0;
  cursor: pointer;
  transition: all 0.3s;
  position: relative;
  background: #fff;
}

.strategy-item:hover {
  border-color: #1890ff;
  box-shadow: 0 2px 8px rgba(0,0,0,0.05);
}

.strategy-item.active {
  background: #e6f7ff;
  border-color: #1890ff;
}

.strat-name {
  font-weight: 600;
  font-size: 14px;
  color: #333;
  margin-bottom: 4px;
}

.strat-desc {
  font-size: 12px;
  color: #999;
  line-height: 1.4;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.arrow-icon {
  position: absolute;
  right: 12px;
  top: 50%;
  transform: translateY(-50%);
  color: #1890ff;
  opacity: 0;
  transition: opacity 0.3s;
}

.strategy-item.active .arrow-icon {
  opacity: 1;
}
</style>