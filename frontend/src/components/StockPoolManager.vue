<template>
  <div>
    <a-page-header title="股票池管理 / 浏览" />

    <!-- Top control area -->
    <div class="controls-wrapper">
      <div class="control-item">
        <span class="control-label">选择股票池:</span>
        <a-select
          v-model:value="selectedPoolId"
          show-search
          placeholder="请选择一个股票池"
          style="width: 350px"
          :options="allPoolsOptions"
          :filter-option="(input, option) => option.label.toLowerCase().includes(input.toLowerCase())"
          @change="handlePoolChange"
          allow-clear
        />
      </div>
      <a-button type="primary" @click="handleCreatePool"><PlusOutlined /> 新建股票池</a-button>
    </div>

    <!-- Main content area -->
    <div v-if="selectedPoolId" style="padding: 0 16px;">
      <a-row :gutter="24">
        <!-- Left side: Table of stocks -->
        <a-col :span="16">
          <a-table
            :columns="columns"
            :data-source="stocksInSelectedPool"
            :loading="isLoadingStocks"
            row-key="dm"
            bordered
          >
            <template #bodyCell="{ column, record }">
              <template v-if="column.key === 'dm'">
                <a @click="handleStockClick(record)">{{ record.dm }}</a>
              </template>
              <template v-if="column.key === 'action'">
                <a-popconfirm
                  title="确定要从本池中移除该股票吗？"
                  ok-text="确定"
                  cancel-text="取消"
                  @confirm="handleRemoveStock(record.dm)"
                >
                  <a-button type="link" danger>移除</a-button>
                </a-popconfirm>
              </template>
            </template>
          </a-table>
        </a-col>

        <!-- Right side: Pool description and actions -->
        <a-col :span="8">
          <a-card title="股票池批注" :loading="isLoadingPoolDetails">
            <template #extra>
              <span>当前聚焦: {{ currentSelectedPool?.name }}</span>
            </template>
            <a-textarea
              v-model:value="currentPoolDescription"
              placeholder="输入关于此股票池的描述或批注..."
              :auto-size="{ minRows: 8, maxRows: 15 }"
            />
            <div class="card-actions">
              <a-popconfirm
                title="确定要删除这个股票池吗？此操作不可撤销。"
                ok-text="确定删除"
                cancel-text="取消"
                @confirm="handleDeletePool"
              >
                <a-button type="danger">删除此股票池</a-button>
              </a-popconfirm>
              <a-button type="primary" @click="handleSaveDescription">保存</a-button>
            </div>
          </a-card>
        </a-col>
      </a-row>

      <!-- ==================== 嵌入的图表组件 ==================== -->
      <div style="margin-top: 24px;">
        <a-divider />
        <ChartsOverView 
          v-if="stockInfoForChart" 
          :stock-code="stockInfoForChart.dm" 
          :stock-name="stockInfoForChart.mc"
          :is-embedded="true" 
        />
      </div>
      <!-- ======================================================= -->

    </div>
    
    <a-empty v-else description="请从上方选择一个股票池以查看详情" style="margin-top: 10%" />

  </div>
</template>

<script setup>
import { ref, onMounted, computed, watch } from 'vue';
import { message } from 'ant-design-vue';
import { PlusOutlined } from '@ant-design/icons-vue';
import request from '@/request';
// --- 1. 引入图表组件 ---
import ChartsOverView from './ChartsOverView.vue';

// --- State ---
const allPools = ref([]);
const selectedPoolId = ref(null);
const stocksInSelectedPool = ref([]);
const currentPoolDescription = ref('');
const isLoadingPools = ref(false);
const isLoadingStocks = ref(false);
const isLoadingPoolDetails = ref(false);
const stockInfoForChart = ref(null); // { dm: 'xxxxxx', mc: 'xxxx' }

// --- Computed ---
const allPoolsOptions = computed(() => 
  allPools.value.map(p => ({ label: p.name, value: p.pool_id }))
);

const currentSelectedPool = computed(() => 
  allPools.value.find(p => p.pool_id === selectedPoolId.value)
);

// --- Watchers ---
watch(currentSelectedPool, (pool) => {
  currentPoolDescription.value = pool ? pool.description : '';
});

// --- Table Columns ---
const columns = [
  { title: '股票代码', dataIndex: 'dm', key: 'dm', width: 120 },
  { title: '股票名称', dataIndex: 'mc', key: 'mc' },
  { title: '操作', key: 'action', width: 120, align: 'center' },
];

// --- Lifecycle ---
onMounted(fetchAllStockPools);

// --- Methods ---
async function fetchAllStockPools() {
  isLoadingPools.value = true;
  try {
    allPools.value = await request.get('/stock_pools');
    // --- 核心修改: 默认加载第一个股票池 ---
    if (allPools.value.length > 0 && !selectedPoolId.value) {
      const firstPoolId = allPools.value[0].pool_id;
      selectedPoolId.value = firstPoolId;
      await fetchStocksInPool(firstPoolId); // 等待股票加载完成
    }
  } catch (error) {
    message.error('加载股票池列表失败');
  } finally {
    isLoadingPools.value = false;
  }
}

async function fetchStocksInPool(poolId) {
  isLoadingStocks.value = true;
  stockInfoForChart.value = null; 
  try {
    stocksInSelectedPool.value = await request.get(`/stock_pools/${poolId}/stocks`);
    // 自动显示第一个股票的图表
    if (stocksInSelectedPool.value.length > 0) {
      stockInfoForChart.value = stocksInSelectedPool.value[0];
    }
  } catch (error) {
    message.error('加载池内股票失败');
    stocksInSelectedPool.value = [];
  } finally {
    isLoadingStocks.value = false;
  }
}

async function handlePoolChange(poolId) {
  if (poolId) {
    await fetchStocksInPool(poolId);
  } else {
    stocksInSelectedPool.value = [];
    stockInfoForChart.value = null;
  }
}

// --- 3. 新增方法，处理表格内股票点击事件 ---
function handleStockClick(stock) {
  stockInfoForChart.value = stock;
}

async function handleCreatePool() {
  const name = prompt('请输入新股票池的名称:');
  if (name && name.trim()) {
    try {
      const newPool = await request.post('/stock_pools', { name: name.trim() });
      message.success(`股票池 "${newPool.name}" 创建成功`);
      await fetchAllStockPools();
      selectedPoolId.value = newPool.pool_id; // Auto-select the new pool
      handlePoolChange(newPool.pool_id);
    } catch (error) {
      message.error(error.response?.data?.description || '创建失败');
    }
  }
}

async function handleDeletePool() {
  if (!selectedPoolId.value) return;
  try {
    await request.delete(`/stock_pools/${selectedPoolId.value}`);
    message.success('股票池已删除');
    selectedPoolId.value = null;
    await fetchAllStockPools();
  } catch (error) {
    message.error('删除失败');
  }
}

async function handleSaveDescription() {
  if (!selectedPoolId.value) return;
  isLoadingPoolDetails.value = true;
  try {
    const updatedPool = await request.put(`/stock_pools/${selectedPoolId.value}`, {
      description: currentPoolDescription.value
    });
    // Update local data to avoid a full refetch
    const index = allPools.value.findIndex(p => p.pool_id === selectedPoolId.value);
    if (index !== -1) {
      allPools.value[index] = updatedPool;
    }
    message.success('批注已保存');
  } catch (error) {
    message.error('保存失败');
  } finally {
    isLoadingPoolDetails.value = false;
  }
}

async function handleRemoveStock(stockCode) {
  if (!selectedPoolId.value) return;
  try {
    await request.delete('/stock_pools/entries', {
      data: { pool_id: selectedPoolId.value, stock_code: stockCode },
    });
    message.success(`已移除股票 ${stockCode}`);
    await fetchStocksInPool(selectedPoolId.value); // Refresh list
  } catch (error) {
    message.error('移除股票失败');
  }
}
</script>

<style scoped>
.controls-wrapper {
  margin: 0 16px 24px 16px;
  display: flex;
  gap: 16px;
  align-items: center;
}
.control-item {
  display: flex;
  align-items: center;
  gap: 8px;
}
.control-label {
  flex-shrink: 0;
}
.card-actions {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
  gap: 8px;
}
</style>
