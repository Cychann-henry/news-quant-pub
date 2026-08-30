<template>
  <div style="padding: 20px;">
    
    <!-- 第一行：标题 + 视图切换 -->
    <div style="display: flex; align-items: center; gap: 24px; margin-bottom: 20px;">
      <h2 style="margin-bottom: 0; font-size: 24px; font-weight: 600;">策略回测看板</h2>
      
      <a-radio-group v-model:value="viewMode" button-style="solid" size="middle">
        <a-radio-button value="list">📝 列表详情</a-radio-button>
        <a-radio-button value="analysis">📊 归因透视</a-radio-button>
      </a-radio-group>
    </div>

    <!-- 第二行：筛选工具栏 -->
    <div style="background: #fff; padding: 16px; border-radius: 8px; margin-bottom: 24px; display: flex; align-items: center; flex-wrap: wrap; gap: 16px; border: 1px solid #f0f0f0;">
      
      <!-- 1. 策略选择 (始终显示) -->
      <div style="display: flex; align-items: center; gap: 8px;">
        <span style="font-weight: bold;">当前策略:</span>
        <a-select
          v-model:value="currentStrategy"
          style="width: 240px"
          placeholder="选择策略加载数据"
          :options="strategyOptions"
          @change="handleStrategyChange"
          :loading="strategyLoading"
          show-search
        >
          <template #notFoundContent>暂无策略数据</template>
        </a-select>

        <!-- 删除策略按钮 -->
        <a-popconfirm
          v-if="currentStrategy"
          :title="`确定要彻底删除策略【${currentStrategy}】及其所有回测记录吗？`"
          ok-text="彻底删除"
          cancel-text="取消"
          @confirm="handleDeleteStrategy"
        >
          <a-button type="primary" danger shape="circle" size="small">
            <template #icon><DeleteOutlined /></template>
          </a-button>
        </a-popconfirm>
      </div>

      <!-- 分隔符 -->
      <a-divider type="vertical" style="height: 24px; background-color: #e8e8e8;" v-if="viewMode === 'list'" />

      <!-- 2. 列表模式专属筛选器 -->
      <template v-if="viewMode === 'list'">
          <!-- 板块筛选 -->
          <div style="display: flex; align-items: center; gap: 8px;">
            <span>板块:</span>
            <a-select
                v-model:value="selectedIndustry"
                style="width: 180px"
                placeholder="全部行业"
                allow-clear
                show-search
                :options="industryOptions"
                @change="fetchData"
            />
          </div>

          <!-- 日期快照 -->
          <div style="display: flex; align-items: center; gap: 8px;">
            <span>快照:</span>
            <a-date-picker 
                v-model:value="filterEndDate" 
                valueFormat="YYYY-MM-DD" 
                placeholder="最新" 
                style="width: 140px"
                allow-clear
                @change="fetchData" 
            />
          </div>

          <!-- 搜索框 -->
          <a-input-search
            v-model:value="searchText"
            placeholder="搜代码(300)或备注"
            style="width: 200px"
            allow-clear
            @search="fetchData"
          />
          
          <!-- 股票代码分段搜索 -->
          <div style="display: flex; align-items: center; gap: 4px;">
            <span>股票代码:</span>
            <a-input
              v-model:value="searchCodePrefix"
              maxlength="3"
              style="width: 50px"
              placeholder="前3位"
              @input="onCodeInput"
            />
            <span>-</span>
            <a-input
              v-model:value="searchCodeSuffix"
              maxlength="3"
              style="width: 50px"
              placeholder="后3位"
              @input="onCodeInput"
            />
            <a-button @click="fetchData" :loading="loading">搜索</a-button>
          </div>
          
          <!-- 刷新按钮 -->
          <a-button @click="fetchData" :loading="loading">
            <ReloadOutlined />
          </a-button>
      </template>
    </div>

    <!-- 模式 A: 列表模式 -->
    <div v-show="viewMode === 'list'">
        <!-- 统计摘要 -->
        <a-row :gutter="16" style="margin-bottom: 24px;">
          <a-col :span="6">
            <a-card size="small">
              <a-statistic 
                title="当前策略记录数" 
                :value="filteredData.length" 
                :suffix="`条`"
              />
            </a-card>
          </a-col>
          <a-col :span="6">
            <a-card size="small">
              <a-tooltip title="当前列表内所有记录的平均收益率">
                 <a-statistic 
                  title="平均收益率" 
                  :value="averageReturn" 
                  :precision="2" 
                  suffix="%" 
                  :value-style="{ color: averageReturn >= 0 ? '#cf1322' : '#3f8600' }" 
                />
              </a-tooltip>
            </a-card>
          </a-col>
          <a-col :span="6">
            <a-card size="small">
              <a-tooltip title="当前列表内收益率 > 0 的占比">
                <a-statistic 
                  title="正收益胜率" 
                  :value="winRatio" 
                  :precision="1" 
                  suffix="%" 
                />
              </a-tooltip>
            </a-card>
          </a-col>
        </a-row>

        <!-- 数据表格 -->
        <a-table
          :columns="computedColumns" 
          :data-source="filteredData"
          :loading="loading"
          row-key="id"
          :pagination="{ 
            pageSize: 20, 
            showSizeChanger: true, 
            pageSizeOptions: ['20', '50', '100', '500'],
            showTotal: (total, range) => `显示 ${range[0]}-${range[1]} 共 ${total} 条` 
          }"
          size="middle"
          :scroll="{ y: 600 }"
        >
          <template #bodyCell="{ column, record }">
            <template v-if="column.key === 'strategy_name'">
              <a-tooltip :title="record.strategy_name">
                <a-tag color="blue" style="max-width: 100%; overflow: hidden; text-overflow: ellipsis;">
                  {{ record.strategy_name }}
                </a-tag>
              </a-tooltip>
            </template>

            <template v-if="column.key === 'stock_code'">
              <span v-if="searchText && record.stock_code.includes(searchText)">
                {{ record.stock_code.split(searchText)[0] }}
                <span style="color: #f50; font-weight: bold;">{{ searchText }}</span>
                {{ record.stock_code.split(searchText)[1] }}
              </span>
              <b v-else>{{ record.stock_code }}</b>
            </template>

            <template v-else-if="column.key === 'return_rate'">
              <div style="display: flex; flex-direction: column;">
                <span :style="{ color: record.return_rate >= 0 ? '#cf1322' : '#3f8600', fontWeight: 'bold' }">
                  {{ record.return_rate !== null ? Number(record.return_rate).toFixed(2) : '--' }}%
                </span>
                <span v-if="record.is_snapshot" style="font-size: 10px; color: #999;">
                  <span v-if="record.return_rate === 0 && record.snapshot_date === filterEndDate">(尚未开始)</span>
                  <span v-else>截至: {{ record.snapshot_date }}</span>
                </span>
              </div>
            </template>
            
            <!-- [新增] 胜率列展示 -->
            <template v-else-if="column.key === 'win_rate'">
              <span :style="{ color: record.win_rate >= 50 ? '#cf1322' : '#3f8600', fontWeight: record.win_rate >= 50 ? 'bold' : 'normal' }">
                {{ record.win_rate ? Number(record.win_rate).toFixed(1) : '0.0' }}%
              </span>
            </template>

            <template v-else-if="column.key === 'max_drawdown'">
              <span style="color: #faad14;">{{ record.max_drawdown ? Number(record.max_drawdown).toFixed(2) : '0.00' }}%</span>
            </template>
            
            <template v-else-if="column.key === 'time_range'">
              <span style="font-size: 12px; color: #666;">
                {{ record.start_date }} ~ {{ record.end_date }}
              </span>
            </template>

            <template v-else-if="column.key === 'action'">
              <a-space>
                <a-button type="link" size="small" @click="handleViewDetail(record)">
                  详情
                </a-button>
                <a-popconfirm title="确定删除这条记录吗？" @confirm="handleDeleteRecord(record.id)">
                   <a-button type="link" size="small" danger>删除</a-button>
                </a-popconfirm>
              </a-space>
            </template>
          </template>
        </a-table>
    </div>

    <!-- 模式 B: 归因透视模式 -->
    <div v-if="viewMode === 'analysis'">
        <BacktestAnalysis :strategy-name="currentStrategy" />
    </div>

    <a-modal
      v-model:open="isDetailModalVisible"
      title="策略回测详情透视"
      width="1200px"
      :footer="null"
      destroyOnClose
      style="top: 20px;"
    >
      <div v-if="currentRecord" style="padding-top: 10px; min-height: 500px;">
        <ChartsTradeDetail 
            :recordId="currentRecord.id" 
            :stockCode="currentRecord.stock_code" 
        />
      </div>
    </a-modal>

  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue';
import axios from 'axios';
import { ReloadOutlined, DeleteOutlined } from '@ant-design/icons-vue';
import { message } from 'ant-design-vue';
import ChartsTradeDetail from './ChartsTradeDetail.vue'; 
import BacktestAnalysis from './BacktestAnalysis.vue'; 

const loading = ref(false);
const strategyLoading = ref(false);
const data = ref([]);
const searchText = ref('');
const filterEndDate = ref(null);
const viewMode = ref('list'); 

// 状态管理
const currentStrategy = ref(null);
const strategyList = ref([]);
const isDetailModalVisible = ref(false);
const currentRecord = ref(null);

// [新增] 行业筛选相关
const selectedIndustry = ref(null);
const industryList = ref([]);

const strategyOptions = computed(() => {
  return strategyList.value.map(name => ({ label: name, value: name }));
});

const industryOptions = computed(() => {
    return industryList.value.map(name => ({ label: name, value: name }));
});

const safeParseFloat = (val, defaultVal = -9999) => {
  if (val === null || val === undefined || val === '') {
    return defaultVal;
  }
  return parseFloat(val);
};

const computedColumns = computed(() => [
  { title: 'ID', dataIndex: 'id', width: 80, sorter: (a, b) => a.id - b.id },
  { title: '策略名称', dataIndex: 'strategy_name', key: 'strategy_name', width: 200, ellipsis: true },
  { title: '代码', dataIndex: 'stock_code', key: 'stock_code', sorter: (a, b) => a.stock_code.localeCompare(b.stock_code), width: 100 },
  // 核心指标列
  { 
    title: '收益率', 
    dataIndex: 'return_rate', 
    key: 'return_rate', 
    sorter: (a, b) => safeParseFloat(a.return_rate) - safeParseFloat(b.return_rate), 
    defaultSortOrder: 'descend', 
    width: 120 
  },
  // [新增] 胜率列 (支持排序)
  { 
    title: '胜率', 
    dataIndex: 'win_rate', 
    key: 'win_rate', 
    sorter: (a, b) => safeParseFloat(a.win_rate) - safeParseFloat(b.win_rate), 
    width: 100 
  },
  { title: '最大回撤', dataIndex: 'max_drawdown', key: 'max_drawdown', sorter: (a, b) => safeParseFloat(a.max_drawdown, 0) - safeParseFloat(b.max_drawdown, 0), width: 120 },
  { title: '交易数', dataIndex: 'trade_count', sorter: (a, b) => a.trade_count - b.trade_count, width: 100 },
  { title: '时间范围', key: 'time_range', width: 220 },
  { title: '创建时间', dataIndex: 'created_at', sorter: (a, b) => new Date(a.created_at) - new Date(b.created_at), width: 180 },
  { title: '操作', key: 'action', width: 150, fixed: 'right' },
]);

const filteredData = computed(() => {
  let res = data.value;
  // 股票代码分段过滤
  if (searchCodePrefix.value || searchCodeSuffix.value) {
    res = res.filter(item => {
      const code = item.stock_code || '';
      const prefixOk = searchCodePrefix.value ? code.startsWith(searchCodePrefix.value) : true;
      const suffixOk = searchCodeSuffix.value ? code.endsWith(searchCodeSuffix.value) : true;
      return prefixOk && suffixOk;
    });
  }
  // 兼容原有的策略名等搜索
  if (searchText.value) {
    const term = searchText.value.replace(/%/g, '').trim().toLowerCase();
    res = res.filter(item => 
      item.stock_code.includes(term) || 
      item.strategy_name.toLowerCase().includes(term)
    );
  }
  return res;
});

const averageReturn = computed(() => {
  if (filteredData.value.length === 0) return 0;
  const total = filteredData.value.reduce((acc, cur) => acc + Number(cur.return_rate || 0), 0);
  return total / filteredData.value.length;
});

const winRatio = computed(() => {
  if (filteredData.value.length === 0) return 0;
  const wins = filteredData.value.filter(item => Number(item.return_rate || 0) > 0).length;
  return (wins / filteredData.value.length) * 100;
});

const fetchStrategies = async () => {
    strategyLoading.value = true;
    try {
        const res = await axios.get('/api/backtest/strategies');
        strategyList.value = res.data;
        if (strategyList.value.length > 0 && !currentStrategy.value) {
            currentStrategy.value = strategyList.value[0];
        } else if (strategyList.value.length === 0) {
            currentStrategy.value = null; 
            data.value = [];
        }
    } catch (error) {
        console.error("获取策略列表失败:", error);
        message.warning("无法加载策略列表");
    } finally {
        strategyLoading.value = false;
    }
}

// [新增] 获取行业列表
const fetchIndustries = async () => {
    if (!currentStrategy.value) return;
    try {
        const res = await axios.get(`/api/backtest/industries?strategy_name=${encodeURIComponent(currentStrategy.value)}`);
        industryList.value = res.data;
    } catch (error) {
        console.error("获取行业列表失败:", error);
    }
}

// 2. 策略变更时触发加载
const handleStrategyChange = () => {
    selectedIndustry.value = null; // 切换策略重置筛选
    fetchIndustries(); // 重新加载该策略的行业
    if (viewMode.value === 'list') {
        fetchData();
    }
    // 如果在 analysis 模式，BacktestAnalysis 组件会监听 props 变化自动刷新
}

// 3. 加载数据 (带上 strategy_name 参数)
const fetchData = async () => {
  // 如果没有选中策略，不加载数据（避免全量加载爆炸）
  if (!currentStrategy.value) {
      data.value = [];
      return;
  }

  loading.value = true;
  try {
    let url = '/api/backtest/leaderboard?limit=10000'; // 限制增加，但带有筛选
    
    // 必传：策略名
    if (currentStrategy.value) {
        url += `&strategy_name=${encodeURIComponent(currentStrategy.value)}`;
    }
    
    // [新增] 传递行业筛选
    if (selectedIndustry.value) {
        url += `&industry=${encodeURIComponent(selectedIndustry.value)}`;
    }
    
    // 可选：快照日期
    if (filterEndDate.value) {
        url += `&date=${filterEndDate.value}`;
    }
    
    const res = await axios.get(url);
    data.value = res.data;
    
    if (data.value.length === 0) {
        message.info("暂无数据");
    }
  } catch (error) {
    console.error("获取回测数据失败:", error);
    message.error("获取数据失败");
  } finally {
    loading.value = false;
  }
};

const handleViewDetail = (record) => {
  currentRecord.value = record;
  isDetailModalVisible.value = true;
};

// [修改] 删除单条记录 (原 handleDelete)
const handleDeleteRecord = async (id) => {
    try {
        await axios.delete(`/api/backtest/records/${id}`);
        data.value = data.value.filter(item => item.id !== id);
        message.success('记录已移除');
    } catch (error) {
        console.error("删除记录失败:", error);
        message.error('删除失败');
    }
};

// [新增] 删除整个策略
const handleDeleteStrategy = async () => {
    if (!currentStrategy.value) return;
    
    const strategyName = currentStrategy.value;
    try {
        await axios.delete(`/api/backtest/strategies?name=${encodeURIComponent(strategyName)}`);
        message.success(`策略【${strategyName}】已彻底清除`);
        
        // 1. 清空当前数据
        data.value = [];
        currentStrategy.value = null;
        selectedIndustry.value = null;
        
        // 2. 重新加载策略列表 (会自动选中下一个可用策略)
        await fetchStrategies();
        if (currentStrategy.value) {
            handleStrategyChange();
        }
        
    } catch (error) {
        console.error("删除策略失败:", error);
        message.error('策略删除失败，请检查后台日志');
    }
};

// 初始化流程：先拿策略 -> 拿默认策略的数据
onMounted(async () => {
    await fetchStrategies();
    if (currentStrategy.value) {
        // 初始化时加载行业和数据
        fetchIndustries();
        fetchData();
    }
});

const searchCodePrefix = ref('');
const searchCodeSuffix = ref('');

// 输入时自动大写
const onCodeInput = () => {
  searchCodePrefix.value = searchCodePrefix.value.replace(/[^0-9]/g, '').slice(0, 3);
  searchCodeSuffix.value = searchCodeSuffix.value.replace(/[^0-9]/g, '').slice(0, 3);
};
</script>