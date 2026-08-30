<template>
  <a-modal
    :open="visible"
    title="加入股票池"
    @cancel="handleCancel"
    @ok="handleOk"
    :confirm-loading="isConfirmLoading"
    ok-text="确认"
    cancel-text="取消"
  >
    <p v-if="stockCode" style="margin-bottom: 16px;">
      正在为股票 <a-tag color="blue">{{ stockCode }}</a-tag> 添加到以下股票池:
    </p>
    
    <a-select
      v-model:value="selectedPoolIds"
      mode="multiple"
      placeholder="请选择或搜索股票池"
      style="width: 100%; margin-bottom: 12px;"
      :options="allPoolsOptions"
      :loading="isLoadingPools"
      :filter-option="(input, option) => option.label.toLowerCase().includes(input.toLowerCase())"
    />

    <a-input-group compact>
      <a-input
        v-model:value="newPoolName"
        style="width: calc(100% - 100px)"
        placeholder="或输入新股票池名称"
        @pressEnter="handleCreateAndAdd"
      />
      <a-button type="primary" @click="handleCreateAndAdd" :loading="isCreating">新建并加入</a-button>
    </a-input-group>

  </a-modal>
</template>

<script setup>
import { ref, watch, computed } from 'vue';
import { message } from 'ant-design-vue';
import request from '@/request'; // 确保您的请求模块路径正确

// --- Props and Emits ---
const props = defineProps({
  visible: {
    type: Boolean,
    required: true,
  },
  stockCode: {
    type: String,
    required: true,
  },
});

const emit = defineEmits(['close']);

// --- Reactive State ---
const allPools = ref([]);
const selectedPoolIds = ref([]);
const newPoolName = ref('');
const isLoadingPools = ref(false);
const isConfirmLoading = ref(false);
const isCreating = ref(false);

// --- Computed Properties ---
const allPoolsOptions = computed(() => {
  return allPools.value.map(pool => ({
    label: pool.name,
    value: pool.pool_id,
  }));
});

// --- Watchers ---
watch(() => props.visible, (isVisible) => {
  if (isVisible) {
    // Reset state and fetch pools every time the modal opens
    selectedPoolIds.value = [];
    newPoolName.value = '';
    fetchAllPools();
  }
});

// --- Methods ---

/**
 * Fetches all available stock pools from the backend.
 */
async function fetchAllPools() {
  isLoadingPools.value = true;
  try {
    allPools.value = await request.get('/stock_pools');
  } catch (error) {
    message.error('加载股票池列表失败');
  } finally {
    isLoadingPools.value = false;
  }
}

/**
 * Handles the main confirmation action.
 */
async function handleOk() {
  if (selectedPoolIds.value.length === 0) {
    message.warn('请至少选择一个股票池');
    return;
  }
  
  isConfirmLoading.value = true;
  try {
    await request.post('/stock_pools/entries', {
      stock_code: props.stockCode,
      pool_ids: selectedPoolIds.value,
    });
    message.success(`股票 ${props.stockCode} 已成功加入所选股票池`);
    emit('close');
  } catch (error) {
    message.error(error.response?.data?.description || '添加失败');
  } finally {
    isConfirmLoading.value = false;
  }
}

/**
 * Creates a new pool and adds the stock to it.
 */
async function handleCreateAndAdd() {
  const name = newPoolName.value.trim();
  if (!name) {
    message.warn('请输入新股票池的名称');
    return;
  }

  isCreating.value = true;
  try {
    // 1. Create the new pool
    const newPool = await request.post('/stock_pools', { name });
    
    // 2. Add the stock to the new pool
    await request.post('/stock_pools/entries', {
      stock_code: props.stockCode,
      pool_ids: [newPool.pool_id],
    });
    
    message.success(`已创建并加入新的股票池 "${name}"`);
    emit('close');
  } catch (error) {
    message.error(error.response?.data?.description || '操作失败');
  } finally {
    isCreating.value = false;
  }
}

/**
 * Closes the modal.
 */
function handleCancel() {
  emit('close');
}
</script>
