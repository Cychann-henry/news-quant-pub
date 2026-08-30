<!-- components/EventManager.vue -->
<template>
  <a-page-header title="事件管理 / 浏览" />

  <!-- 顶部筛选控制区 -->
  <div style="margin-bottom: 16px; display: flex; flex-direction: column; gap: 12px;">
    <!-- Autocomplete 及模式切换 -->
    <div style="display: flex; align-items: center; gap: 8px;">
      <span style="flex-shrink: 0;">筛选事件:</span>
      <a-auto-complete
        v-model:value="autoCompleteValue"
        :options="allEventsOptions"
        style="width: 350px"
        placeholder="输入并选择事件进行筛选"
        @select="handleSelectEvent"
        :filter-option="(input, option) => option.label.toUpperCase().includes(input.toUpperCase())"
      />
      <a-button @click="createNewEvent">＋ 新建事件</a-button>
      <a-button @click="toggleSelectMode">
        {{ isMultiSelectMode ? '切换为单选模式' : '切换为多选模式' }}
      </a-button>
    </div>

    <!-- 已选事件展示区 (Closable Tags) -->
    <div v-if="selectedEvents.length" style="display: flex; flex-wrap: wrap; align-items: center; gap: 8px;">
      <span style="flex-shrink: 0;">当前筛选:</span>
      <a-tag
        v-for="event in selectedEvents"
        :key="event.id"
        closable
        @close="handleRemoveEvent(event)"
        color="blue"
      >
        {{ event.name }} ({{ event.start_date }} ~ {{ event.end_date }})
      </a-tag>
      <a-button v-if="isMultiSelectMode" type="link" danger size="small" @click="clearAllSelectedEvents">全部清除</a-button>
    </div>
  </div>

  <a-row :gutter="24" style="flex-grow: 1;">
    <!-- 主体区域：时间线 -->
    <a-col :span="16" style="padding:0 16px; min-height: 500px;">
      <div style="margin-bottom: 12px; display:flex; gap: 12px; align-items: center">
          <a-input-search
              v-model:value="newsSearchTerm"
              placeholder="在当前结果中搜索新闻标题或内容"
              style="width: 300px"
              allow-clear
          />
          <a-button @click="expandAll" :disabled="filteredNews.length === 0">一键展开</a-button>
          <a-button @click="collapseAll" :disabled="filteredNews.length === 0">一键收起</a-button>
      </div>

      <div v-if="loadingNews" style="text-align: center; margin-top: 20%;">
        <a-spin size="large" tip="加载新闻中..." />
      </div>

      <!-- ✅【修改】恢复使用 a-timeline 作为容器 -->
      <a-timeline mode="left" v-else-if="filteredNews.length > 0">
        <!-- 批注：将所有丰富的交互功能都放入 a-timeline-item 中 -->
        <a-timeline-item v-for="n in filteredNews" :key="n.url">
            <div style="display: flex; justify-content: space-between; align-items: center">
                <a :href="n.url" target="_blank" style="font-weight: bold">{{ n.title }}</a>
                <a-space>
                    <span style="color:#999; font-size: 0.9em; padding-right: 8px;">
                      {{ dayjs(n.date).format('YYYY-MM-DD') }}
                    </span>
                    <a-button size="small" type="link" @click="callApi(n)" :loading="n.loadingAiAnalysis">AI API</a-button>
                    <a-button type="link" size="small" @click="toggle(n.url)">
                        {{ expanded[n.url] ? '收起' : '详情' }}
                    </a-button>
                </a-space>
            </div>

            <!-- 批注：可展开的详情区域，与 News.vue 完全一致 -->
            <div v-if="expanded[n.url]" style="border: 1px solid #f0f0f0; padding: 12px; margin-top: 8px; border-radius: 4px;">
                <div style="margin-bottom: 5px; color: #888">点赞数：{{ n.likes }}</div>
                <div style="display: flex; align-items: flex-start; gap: 16px;">
                    <div style="flex: 1;">
                        <strong>AI摘要：</strong><br />
                        <a-textarea v-model:value="n.ai_summary" :auto-size="{ minRows: 2, maxRows: 4 }" placeholder="AI 摘要将显示在这里" readonly />
                    </div>
                    <div style="flex: 1;">
                        <strong>AI事件分析：</strong>
                        <div v-if="n.ai_json && n.ai_json.length > 0">
                            <a-textarea
                                :value="formatAiJsonEvent(n.ai_json[n.currentAiJsonIndex || 0])"
                                :auto-size="{ minRows: 2, maxRows: 6 }"
                                readonly
                            />
                            <div style="margin-top: 6px; text-align: center;">
                                <a-button size="small" @click="prevAiJsonEvent(n)" :disabled="(n.currentAiJsonIndex || 0) === 0">上一事件</a-button>
                                <span style="margin: 0 10px;">{{ (n.currentAiJsonIndex || 0) + 1 }} / {{ n.ai_json.length }}</span>
                                <a-button size="small" @click="nextAiJsonEvent(n)" :disabled="(n.currentAiJsonIndex || 0) === n.ai_json.length - 1">下一事件</a-button>
                            </div>
                        </div>
                        <a-textarea v-else value="无 AI 事件分析数据" :auto-size="{ minRows: 2, maxRows: 6 }" readonly />
                    </div>
                </div>

                <div style="margin-top: 10px">
                    <strong>批注：</strong>
                    <a-textarea v-model:value="n.comment" :auto-size="{ minRows: 2, maxRows: 4 }" placeholder="请输入批注..." />
                    <div style="margin-top: 6px; text-align: right">
                        <a-button size="small" type="primary" @click="saveComment(n)">确认批注</a-button>
                    </div>
                </div>
            </div>
        </a-timeline-item>
      </a-timeline>

      <a-empty v-else description="未找到相关新闻，请尝试选择其他事件" style="margin-top:20%" />
    </a-col>

    <!-- 右侧：事件整体批注固定栏 -->
    <a-col :span="8">
      <a-card title="事件批注" :loading="loadingSummary">
        <div style="margin-bottom: 8px; color: #888;">
          当前聚焦: {{ summaryTargetEventName || '无 (选择单个事件以查看批注)' }}
        </div>
        <a-textarea v-model:value="summary" :auto-size="{minRows: 8}" :disabled="!summaryTargetEventName" />
        <div style="margin-top:8px; display: flex; justify-content: flex-end; gap: 8px;">
          <a-popconfirm
            title="确定要删除这个事件吗？此操作不可撤销。"
            ok-text="确定删除"
            cancel-text="取消"
            @confirm="deleteCurrentEvent"
            :disabled="!summaryTargetEventName"
          >
            <a-button type="danger" :disabled="!summaryTargetEventName">删除此事件</a-button>
          </a-popconfirm>
          <a-button type="primary" @click="saveSummary" :disabled="!summaryTargetEventName">保存</a-button>
        </div>
      </a-card>
    </a-col>
  </a-row>
</template>

<script setup>
// 批注：此处的 <script> 部分与上一版完全相同，因为所有交互逻辑和状态管理都已实现，
// 仅需修改 <template> 即可完成您的要求。
import { ref, onMounted, computed, watch, reactive } from 'vue';
import { message } from 'ant-design-vue';
import request from '@/request';
import dayjs from 'dayjs';

// --- 基础状态定义 ---
const allEvents = ref([]);
const selectedEvents = ref([]);
const news = ref([]); // 存储从后端获取的原始新闻列表
const loadingNews = ref(false);
const autoCompleteValue = ref('');
const isMultiSelectMode = ref(false);
const expanded = reactive({}); // 控制详情展开
const newsSearchTerm = ref(''); // 新闻列表的文本搜索

// --- 批注相关状态 ---
const summary = ref('');
const summaryTargetEventName = ref('');
const loadingSummary = ref(false);

// --- 计算属性 ---
const allEventsOptions = computed(() => {
  return allEvents.value.map(e => ({
    value: e.name,
    label: `${e.name} (${e.start_date} ~ ${e.end_date})`,
    event: e,
  }));
});

const filteredNews = computed(() => {
    if (!newsSearchTerm.value) {
        return news.value;
    }
    const lowerCaseSearchTerm = newsSearchTerm.value.toLowerCase();
    return news.value.filter(item => {
        const titleMatch = item.title && item.title.toLowerCase().includes(lowerCaseSearchTerm);
        const contentMatch = item.content && item.content.toLowerCase().includes(lowerCaseSearchTerm);
        const commentMatch = item.comment && item.comment.toLowerCase().includes(lowerCaseSearchTerm);
        const summaryMatch = item.ai_summary && item.ai_summary.toLowerCase().includes(lowerCaseSearchTerm);
        return titleMatch || contentMatch || commentMatch || summaryMatch;
    });
});

// --- 核心逻辑 ---
watch(selectedEvents, () => {
  fetchNewsBySelectedEvents();
  fetchSummaryForSelectedEvents();
}, { deep: true, immediate: true });

onMounted(async () => {
  console.log('前端日志: EventManager.vue 已挂载, 开始初始化...');
  await fetchAllEvents();
  if (allEvents.value.length > 0 && selectedEvents.value.length === 0) {
      selectedEvents.value = [allEvents.value[0]];
  }
});

async function fetchAllEvents() {
    try {
        allEvents.value = await request.get('/events');
    } catch (error) {
        message.error('加载事件列表失败');
    }
}

async function fetchNewsBySelectedEvents() {
    loadingNews.value = true;
    news.value = [];
    expanded.value = {}; 
    if (selectedEvents.value.length === 0) {
        loadingNews.value = false;
        return;
    }
    const names = selectedEvents.value.map(e => e.name);
    try {
        const res = await request.get('/event', { params: { 'names[]': names } });
        news.value = res.map(item => ({
            ...item,
            loadingAiAnalysis: false,
            currentAiJsonIndex: 0,
        }));
    } catch (error) {
        message.error('加载新闻列表失败');
    } finally {
        loadingNews.value = false;
    }
}
async function fetchSummaryForSelectedEvents() { 
    if (selectedEvents.value.length === 1) {
        const eventName = selectedEvents.value[0].name;
        summaryTargetEventName.value = eventName;
        loadingSummary.value = true;
        try {
            const data = await request.get(`/event/${eventName}`);
            summary.value = data.summary_md;
        } catch (error) {
            message.error(`加载“${eventName}”的批注失败`);
        } finally {
            loadingSummary.value = false;
        }
    } else {
        summary.value = '';
        summaryTargetEventName.value = '';
    }
}
async function saveSummary() { 
    if (!summaryTargetEventName.value) return;
    await request.put('/event', { name: summaryTargetEventName.value, summary_md: summary.value });
    message.success('批注已保存');
}

// --- 事件处理器 ---
function handleSelectEvent(value, option) { 
    const event = option.event;
    if (isMultiSelectMode.value) {
        if (!selectedEvents.value.some(e => e.id === event.id)) {
            selectedEvents.value.push(event);
        } else {
            message.info(`事件“${event.name}”已在筛选列表中。`);
        }
    } else {
        selectedEvents.value = [event];
    }
    autoCompleteValue.value = '';
}
function handleRemoveEvent(eventToRemove) { 
    selectedEvents.value = selectedEvents.value.filter(e => e.id !== eventToRemove.id);
}
function clearAllSelectedEvents() { 
    selectedEvents.value = [];
}
async function createNewEvent() { 
    const name = prompt('请输入新事件的名称:');
    if (name && name.trim()) {
        await request.post('/event', { name: name.trim() });
        message.success(`事件“${name.trim()}”创建成功`);
        await fetchAllEvents();
    }
}
async function deleteCurrentEvent() { 
    if (!summaryTargetEventName.value) return;
    const eventNameToDelete = summaryTargetEventName.value;
    await request.delete(`/event/${eventNameToDelete}`);
    message.success(`事件“${eventNameToDelete}”已成功删除。`);
    selectedEvents.value = selectedEvents.value.filter(e => e.name !== eventNameToDelete);
    await fetchAllEvents();
}
function toggleSelectMode() { 
    isMultiSelectMode.value = !isMultiSelectMode.value;
    const modeText = isMultiSelectMode.value ? '多选' : '单选';
    message.info(`已切换到${modeText}模式`);
    if (!isMultiSelectMode.value && selectedEvents.value.length > 1) {
        selectedEvents.value = [selectedEvents.value[0]];
    }
}

function toggle(url) {
  expanded[url] = !expanded[url];
}

function expandAll() {
  if (filteredNews.value.length === 0) return;
  filteredNews.value.forEach(item => {
    expanded[item.url] = true;
  });
}

function collapseAll() {
  if (filteredNews.value.length === 0) return;
  filteredNews.value.forEach(item => {
    expanded[item.url] = false;
  });
}

async function callApi(item) {
  if (item.loadingAiAnalysis) return;
  item.loadingAiAnalysis = true;
  message.loading(`正在为“${item.title}”请求AI分析...`, 0.8);
  try {
    // 调用分析接口，但我们不直接用它的返回结果来更新UI
    await request.post('/ai_news/analyze', {
      url: item.url
    });
    // 而是重新获取这条新闻的最新数据，确保数据一致性
    const updatedNewsData = await request.get('/news/list', { params: { date: dayjs(item.date).format('YYYY-MM-DD'), url: item.url } });
    
    const index = news.value.findIndex(n => n.url === item.url);
    if (index !== -1) {
        // 更新时，保留前端状态，只覆盖后端返回的字段
        const currentItem = news.value[index];
        news.value[index] = { ...currentItem, ...updatedNewsData };
    }
    message.success(`“${item.title}”的AI分析已更新。`);
  } catch (error) {
    message.error(`AI分析请求失败: ${error.response?.data?.error || error.message}`);
  } finally {
    item.loadingAiAnalysis = false;
  }
}

async function saveComment(item) {
  try {
    await request.post('/news/comment', {
      url: item.url,
      comment: item.comment
    });
    message.success(`已同步“${item.title}”的批注`);
  } catch (err) {
    message.error('保存批注失败');
  }
}

function prevAiJsonEvent(item) {
  if ((item.currentAiJsonIndex || 0) > 0) {
    item.currentAiJsonIndex--;
  }
}

function nextAiJsonEvent(item) {
  if (item.ai_json && (item.currentAiJsonIndex || 0) < item.ai_json.length - 1) {
    item.currentAiJsonIndex++;
  }
}

function formatAiJsonEvent(event) {
  if (!event) return '';
  return JSON.stringify(event, null, 2);
}

</script>

<style scoped>
/* 可以在此添加特定样式 */
</style>
