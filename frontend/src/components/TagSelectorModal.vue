<!-- components/TagSelectorModal.vue -->
<template>
  <a-modal
    :visible="visible"
    title="将新闻添加到事件"
    @ok="handleConfirm"
    @cancel="handleCancel"
    :confirm-loading="confirmLoading"
    ok-text="确认添加"
    cancel-text="取消"
    width="600px"
  >
    <div v-if="newsItem" style="margin-bottom: 16px;">
      <strong>新闻:</strong> {{ newsItem.title }}
    </div>
    <!-- ✅【修改】将搜索框和新建按钮放在一行 -->
    <div style="display: flex; gap: 8px; margin-bottom: 8px;">
      <a-input-search
        v-model:value="searchTerm"
        placeholder="搜索事件"
        style="flex-grow: 1;"
      />
      <a-button @click="handleCreateEvent" type="dashed">＋ 新建事件</a-button>
    </div>
    <div style="height: 300px; overflow-y: auto; border: 1px solid #d9d9d9; border-radius: 4px; padding: 8px;">
        <a-checkbox-group v-model:value="checkedEventIds" style="width: 100%;">
            <a-row>
                <a-col :span="24" v-for="event in filteredEvents" :key="event.value">
                    <a-checkbox :value="event.value">{{ event.label }}</a-checkbox>
                </a-col>
            </a-row>
        </a-checkbox-group>
        <a-empty v-if="!filteredEvents.length" description="未找到匹配事件" />
    </div>
  </a-modal>
</template>

<script setup>
import { ref, computed, watch } from 'vue';
import { message } from 'ant-design-vue';
import request from '@/request';

// 批注：接收来自父组件的 props
const props = defineProps({
  visible: {
    type: Boolean,
    required: true,
  },
  newsItem: {
    type: Object,
    default: null,
  },
});

// 批注：定义向父组件发出的事件
const emit = defineEmits(['close']);

// 批注：组件内部状态
const allEvents = ref([]);
const checkedEventIds = ref([]);
const searchTerm = ref('');
const confirmLoading = ref(false);

// 批注：监听模态框可见性，当可见时加载事件列表
watch(() => props.visible, (newVal) => {
  if (newVal) {
    console.log('前端日志: 标签选择模态框已打开，正在加载事件列表...');
    fetchEvents();
  } else {
    // 批注：关闭时清空状态，避免下次打开时显示旧数据
    checkedEventIds.value = [];
    searchTerm.value = '';
  }
});

// 批注：根据搜索词过滤事件列表
const filteredEvents = computed(() => {
  const options = allEvents.value.map(e => ({
    value: e.id,
    label: `${e.name} (${e.start_date} ~ ${e.end_date})`,
  }));

  if (!searchTerm.value) {
    return options;
  }
  return options.filter(e => e.label.toLowerCase().includes(searchTerm.value.toLowerCase()));
});

// 批注：从后端获取所有事件
async function fetchEvents() {
  try {
    allEvents.value = await request.get('/events');
  } catch (error) {
    message.error('加载事件列表失败');
  }
}

// 批注：点击“确认添加”按钮的逻辑
async function handleConfirm() {
  if (checkedEventIds.value.length === 0) {
    message.warning('请至少选择一个事件');
    return;
  }
  if (!props.newsItem) {
    message.error('错误：未指定新闻');
    return;
  }

  confirmLoading.value = true;
  try {
    const payload = {
      article_url: props.newsItem.url,
      event_ids: checkedEventIds.value,
    };
    console.log('前端日志: 正在提交新闻到事件:', payload);
    await request.post('/event/news', payload);
    message.success('成功添加到指定事件');
    emit('close'); // 成功后关闭模态框
  } catch (error) {
    message.error(error.response?.data?.message || '添加失败');
  } finally {
    confirmLoading.value = false;
  }
}

// 批注：点击“取消”或遮罩层关闭模态框
function handleCancel() {
  emit('close');
}

// ✅【新增】处理新建事件的函数
async function handleCreateEvent() {
  const name = prompt('请输入新事件的名称:');
  if (name && name.trim()) {
    try {
      console.log(`前端日志 (Modal): 正在创建新事件 “${name.trim()}”...`);
      await request.post('/event', { name: name.trim() });
      message.success(`事件“${name.trim()}”创建成功`);
      // 批注：创建成功后，立即刷新列表，以便用户可以马上选择
      await fetchEvents();
    } catch(error) {
      // 批注：显示后端返回的错误信息，如“事件已存在”
      message.error(error.response?.data?.message || '创建失败');
    }
  }
}
</script>
