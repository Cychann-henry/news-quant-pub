<template>
  <div>
    <a-space direction="vertical" style="margin-bottom: 20px; width: 100%">
      <a-space>
        <a-date-picker v-model:value="selectedDate" @change="onDateChange" />
        <a-button @click="prevDay">前一天</a-button>
        <a-button @click="nextDay">后一天</a-button>
        <a-button @click="goToLatestDate" :disabled="!latestAvailableDate">最新日期</a-button>
        <a-button @click="openAllNewsPages">打开所有页面</a-button>
      </a-space>
      <a-space>
        <a-select v-model:value="sortOption" style="width: 160px" @change="applySort">
          <a-select-option value="likes_desc">按点赞数 ↓</a-select-option>
          <a-select-option value="likes_asc">按点赞数 ↑</a-select-option>
          <a-select-option value="time_desc">按时间 ↓</a-select-option>
          <a-select-option value="time_asc">按时间 ↑</a-select-option>
        </a-select>
        <a-input-search
          v-model:value="keyword"
          placeholder="关键词筛选"
          style="width: 200px"
          @search="applyFilter"
          allow-clear
        />
        <a-input
          v-model:value="minLikes"
          placeholder="最低点赞数"
          style="width: 120px"
          type="number"
          min="0"
          @change="applyFilter"
          allow-clear
        />
        <a-button @click="expandAll" :disabled="filteredNewsList.length === 0">一键展开</a-button>
        <a-button @click="collapseAll" :disabled="filteredNewsList.length === 0">一键收起</a-button>
        <!-- 新增：一键调用AI API功能 -->
        <a-button @click="callApiForAllFilteredNews" :loading="batchApiLoading" :disabled="filteredNewsList.length === 0 || batchApiLoading">批量AI分析</a-button>
      </a-space>
    </a-space>

    <div style="height:calc(100vh - 220px); overflow-y:auto; padding-right: 16px;">
        <a-list item-layout="vertical" :data-source="filteredNewsList" bordered>
            <template #renderItem="{ item }">
                <a-list-item>
                    <div style="display: flex; justify-content: space-between; align-items: center">
                        <a :href="item.url" target="_blank" style="font-weight: bold">{{ item.title }}</a>
                        <a-space>
                            <a-button type="link" size="small" @click="openTagModal(item)">
                                添加到事件
                            </a-button>
                            <a-button size="small" type="link" @click="callApi(item)" :loading="item.loadingAiAnalysis">AI API</a-button>
                            <a-button type="link" size="small" @click="toggle(item.url)">
                                {{ expanded[item.url] ? '收起' : '详情' }}
                            </a-button>
                        </a-space>
                    </div>

                    <div style="margin-top: 5px">点赞数：{{ item.likes }}｜日期：{{ item.date }}</div>

                    <div v-if="expanded[item.url]">
                        <div style="margin-top: 10px; display: flex; align-items: flex-start;">
                            <div style="flex: 1; padding-right: 10px;">
                                <strong>AI摘要：</strong>（由 AI 生成）<br />
                                <a-textarea v-model:value="item.ai_summary" :auto-size="{ minRows: 2, maxRows: 4 }" placeholder="AI 摘要将显示在这里" readonly />
                            </div>
                            <div style="flex: 1; padding-left: 10px;">
                                <strong>AI事件分析：</strong>（由 AI 生成）
                                <div v-if="item.ai_json && item.ai_json.length > 0">
                                    <a-textarea
                                        :value="formatAiJsonEvent(item.ai_json[item.currentAiJsonIndex || 0])"
                                        :auto-size="{ minRows: 2, maxRows: 6 }"
                                        placeholder="AI JSON 分析结果将显示在这里"
                                        readonly
                                    />
                                    <div style="margin-top: 6px; text-align: center;">
                                        <a-button size="small" @click="prevAiJsonEvent(item)" :disabled="item.currentAiJsonIndex === 0">上一事件</a-button>
                                        <span style="margin: 0 10px;">{{ (item.currentAiJsonIndex || 0) + 1 }} / {{ item.ai_json.length }}</span>
                                        <a-button size="small" @click="nextAiJsonEvent(item)" :disabled="item.currentAiJsonIndex === item.ai_json.length - 1">下一事件</a-button>
                                    </div>
                                </div>
                                <a-textarea v-else value="无 AI 事件分析数据" :auto-size="{ minRows: 2, maxRows: 6 }" readonly />
                            </div>
                        </div>

                        <div style="margin-top: 10px">
                            <strong>批注：</strong>
                            <a-textarea v-model:value="item.comment" :auto-size="{ minRows: 2, maxRows: 4 }" placeholder="请输入批注（支持 markdown 语法）" />
                            <div style="margin-top: 6px; text-align: right">
                                <a-button size="small" type="primary" @click="saveComment(item)">确认批注</a-button>
                            </div>
                        </div>
                    </div>
                </a-list-item>
            </template>
        </a-list>

        <a-empty v-if="newsListLoadedOnce && filteredNewsList.length === 0 && (keyword || minLikes)" description="没有找到匹配的新闻" style="margin-top:20%" />
        <a-empty v-else-if="newsListLoadedOnce && filteredNewsList.length === 0 && !(keyword || minLikes)" description="该日无新闻数据" style="margin-top:20%" />
        <a-empty v-else-if="!newsListLoadedOnce" description="正在加载数据..." style="margin-top:20%" />
    </div>
  </div>
    <!-- ✅【新增】添加并绑定模态框组件 -->
  <TagSelectorModal
    :visible="isTagModalVisible"
    :news-item="currentNewsItem"
    @close="isTagModalVisible = false"
  />
</template>

<script setup>
import { ref, onMounted, computed, reactive, watch } from 'vue';
import { message } from 'ant-design-vue';
import dayjs from 'dayjs';
import axios from '@/request' // 你已有的封装 axios 实例
import TagSelectorModal from './TagSelectorModal.vue'; 

// --- 全局日期持久化相关 ---
const SELECTED_DATE_STORAGE_KEY = 'news_app_selected_date';

// selectedDate 初始化为当前日期，onMounted 中会根据 localStorage 或最新日期进行更新
const selectedDate = ref(dayjs());

// 监听 selectedDate 的变化，并将其保存到 localStorage
watch(selectedDate, (newDate) => {
  localStorage.setItem(SELECTED_DATE_STORAGE_KEY, newDate.format('YYYY-MM-DD'));
}, { immediate: false }); // 初始时不立即写入，等待 onMounted 中的逻辑设置最终的初始值

// newsList 存储从后端获取的原始新闻列表（当日所有新闻，未过滤未排序）
const newsList = ref([]);
const sortOption = ref('likes_desc');
const keyword = ref('');
// 新增：最低点赞数筛选
const minLikes = ref(70); // 可以设置为null或0，根据需求决定初始状态
// 用于存储从 news_tags 接口获取到的最新可用日期 (dayjs 对象)
const latestAvailableDate = ref(null);
// 标记新闻列表是否已至少加载过一次，用于控制空状态显示
const newsListLoadedOnce = ref(false);

// 用于控制每个新闻项的详情展开/收起状态，key 为 item.url
const expanded = reactive({}); // 改为 reactive 以便动态添加属性

// --- 新增变量和函数：事件操作相关 ---
const events = ref([]); // 存储从后端获取的事件列表
const batchApiLoading = ref(false); // 新增：用于控制批量API调用的加载状态

// ✅【新增】控制模态框的状态
const isTagModalVisible = ref(false);
const currentNewsItem = ref(null);

const loadEvents = async () => {
  try {
    const response = await axios.get('/events');
    events.value = response; // 假设 response.data 直接是数组
  } catch (error) {
    console.error('Error fetching events:', error);
    message.error('加载事件列表失败。');
  }
};

async function addNewsToEvent (eventName, item) {
  try {
    await axios.post('/event/news', {
      name: eventName,
      url: item.url,
      date: dayjs(item.date || item.pub_date).format('YYYY-MM-DD')
    });
    message.success(`已加入「${eventName}」`);
  } catch (error) {
    console.error('加入事件失败:', error);
    message.error(`加入事件失败：${error.response?.data?.error || error.message}`);
  }
}

async function createAndAddNewsToEvent (item) {
  const name = prompt('事件名称?')?.trim();
  if (!name) return;
  try {
    await axios.post('/event', { name });
    await loadEvents(); // 重新加载事件列表以包含新创建的事件
    await addNewsToEvent(name, item); // 将新闻加入新创建的事件
  } catch (error) {
    console.error('创建并加入事件失败:', error);
    message.error(`创建并加入事件失败：${error.response?.data?.error || error.message}`);
  }
}

async function removeNewsFromEvent (item) {
  // This function assumes 'item.currentEvent' exists and holds the name of the event to remove from.
  // In your original News.vue, current-event was always null, so this might need clarification on how it's determined.
  if (!item.currentEvent) {
    message.warning('当前新闻没有关联的事件可以移除。');
    return;
  }
  try {
    await axios.delete('/event/news', { data: { name: item.currentEvent, url: item.url } });
    message.success('已移出事件');
    // Optionally, you might want to update item.currentEvent = null here if the UI needs to reflect this change
  } catch (error) {
    console.error('移出事件失败:', error);
    message.error(`移出事件失败：${error.response?.data?.error || error.message}`);
  }
}

// --- 新增函数：从 news_tags 接口获取最新日期 ---
const fetchLatestDateFromTags = async () => {
  try {
    const response = await axios.get('/news_tags');
    console.log('获取到的新闻标签:', response);
    if (!Array.isArray(response) || response.length === 0) {  
      console.warn('news_tags 接口返回的数据格式不正确或为空。');
      message.warning('未能从新闻标签接口获取到最新日期。');
      return;
    }
    const newsTags = response; // 假设 response.data 直接是数组

    let maxDate = null;
    if (Array.isArray(newsTags) && newsTags.length > 0) {
      newsTags.forEach(tag => {
        if (tag.date) {
          const currentDate = dayjs(tag.date);
          // 确保日期有效且是最新
          if (currentDate.isValid() && (!maxDate || currentDate.isAfter(maxDate))) {
            maxDate = currentDate;
          }
        }
      });
    }

    if (maxDate) {
      latestAvailableDate.value = maxDate;
    } else {
      console.warn('No valid dates found in news_tags API response.');
      message.warning('未能从新闻标签接口获取到最新日期。');
    }
  } catch (error) {
    console.error('Error fetching news tags:', error);
    message.error('加载最新日期失败，请检查网络或接口。');
  }
};

// --- onMounted 钩子：页面加载时执行 ---
onMounted(async () => {
  // 1. 优先获取最新可用日期（异步操作）
  await fetchLatestDateFromTags();

  // 2. 尝试从 localStorage 读取存储的日期
  const storedDateString = localStorage.getItem(SELECTED_DATE_STORAGE_KEY);
  const storedDateDayjs = storedDateString && dayjs(storedDateString).isValid() ? dayjs(storedDateString) : null;

  // 3. 确定最终的初始日期：
  //    如果 localStorage 中有有效日期，则使用 localStorage 的日期。
  //    否则，如果获取到了最新可用日期，则使用最新可用日期。
  //    否则，保持 selectedDate 的初始值（当前日期）。
  if (storedDateDayjs) {
    selectedDate.value = storedDateDayjs;
  } else if (latestAvailableDate.value) {
    selectedDate.value = latestAvailableDate.value;
  }
  // 确保将最终确定的初始日期保存到 localStorage，并触发 watch 机制
  // 注意：此处不再需要手动 setItem，因为 selectedDate.value 的变化会触发 watch

  // 4. 加载当前 selectedDate 的新闻列表
  await onDateChange(selectedDate.value, selectedDate.value.format('YYYY-MM-DD'));
  newsListLoadedOnce.value = true; // 标记新闻已加载

  // 5. 加载事件列表 (仅加载一次)
  await loadEvents();
});


// --- onDateChange 函数：日期选择器变化或前后天按钮点击时调用 ---
const onDateChange = async (date, dateString) => {
  if (!dateString) return; // 确保日期字符串有效

  try {
    // 请求指定日期的新闻列表
    const res = await axios.get('/news/list', {
      params: { date: dateString }
    });

    // 假设 res.data 是新闻列表数组
    const rawNewsData = res.data || res;
    if (!Array.isArray(rawNewsData)) {
        console.error('API response for news list is not an array:', rawNewsData);
        newsList.value = []; // 清空列表
        message.error('新闻数据格式不正确。');
        return;
    }

    newsList.value = rawNewsData.map(item => ({
        ...item,
        loadingAiAnalysis: false, // 为每个新闻项添加加载状态
        currentAiJsonIndex: 0, // 为每个新闻项添加 AI JSON 当前索引
        currentEvent: null // Initialize currentEvent as null for each news item, if it's not provided by the backend directly.
                         // If your backend for '/news/list' can provide which event a news item belongs to, populate it here.
    }));
    expanded.value = {}; // 切换日期时，重置所有新闻的展开状态
    // message.info(`已加载 ${dateString} 的新闻`); // 可选提示
  } catch (error) {
    console.error('请求失败:', error);
    message.error('加载新闻失败');
    newsList.value = []; // 清空列表，避免显示旧数据
    expanded.value = {}; // 重置展开状态
  }
};

// --- 计算属性：根据关键词和排序选项过滤和排序新闻列表 ---
const filteredNewsList = computed(() => {
  let filtered = newsList.value;

  // 1. 应用关键词筛选
  if (keyword.value) {
    const lowerCaseKeyword = keyword.value.toLowerCase();
    filtered = filtered.filter(item => {
      const title = item.title ? String(item.title) : '';
      const content = item.content ? String(item.content) : ''; // 确保内容也参与搜索
      const comment = item.comment ? String(item.comment) : ''; // 确保批注也参与搜索
      const aiSummary = item.ai_summary ? String(item.ai_summary) : ''; // 搜索 AI 摘要
      const aiJson = item.ai_json ? JSON.stringify(item.ai_json) : ''; // 搜索 AI JSON

      return title.toLowerCase().includes(lowerCaseKeyword) ||
             content.toLowerCase().includes(lowerCaseKeyword) ||
             comment.toLowerCase().includes(lowerCaseKeyword) ||
             aiSummary.toLowerCase().includes(lowerCaseKeyword) ||
             aiJson.toLowerCase().includes(lowerCaseKeyword);
    });
  }

  // 2. 应用点赞数筛选
  if (minLikes.value !== null && minLikes.value !== '' && !isNaN(Number(minLikes.value))) {
    const min = Number(minLikes.value);
    filtered = filtered.filter(item => (item.likes || 0) >= min);
  }

  // 3. 应用排序
  // 使用 [...filtered] 创建副本，避免直接修改原始数组，触发不必要的副作用
  switch (sortOption.value) {
    case 'likes_desc':
      return [...filtered].sort((a, b) => (b.likes || 0) - (a.likes || 0));
    case 'likes_asc':
      return [...filtered].sort((a, b) => (a.likes || 0) - (b.likes || 0));
    case 'time_desc':
      // 假设 item.date 格式为 "YYYY-MM-DD HH:mm:ss" 或 "YYYY-MM-DD"，可被 new Date() 解析
      return [...filtered].sort((a, b) => new Date(b.date) - new Date(a.date));
    case 'time_asc':
      return [...filtered].sort((a, b) => new Date(a.date) - new Date(b.date));
    default:
      return filtered; // 默认返回过滤后的列表，不排序
  }
});

// --- 事件处理函数：仅更新相关 ref，计算属性会自动响应 ---
const applySort = () => {
  // sortOption 的 v-model 会自动更新 sortOption.value，
  // 从而触发 filteredNewsList 重新计算。此处无需额外逻辑。
};

const applyFilter = () => {
  // keyword 的 v-model 会自动更新 keyword.value，
  // 从而触发 filteredNewsList 重新计算。此处无需额外逻辑。
};


const saveComment = async (item) => {
  try {
    await axios.post('/news/comment', {
      date: item.date.split(' ')[0], // 只取YYYY-MM-dd 部分
      url: item.url,
      comment: item.comment
    });
    message.success(`已同步“${item.title}”的批注`);
  } catch (err) {
    console.error('保存失败：', err);
    message.error('保存失败，请稍后再试');
  }
};

const prevDay = () => {
  selectedDate.value = selectedDate.value.subtract(1, 'day');
  onDateChange(selectedDate.value, selectedDate.value.format('YYYY-MM-DD'));
};

const nextDay = () => {
  selectedDate.value = selectedDate.value.add(1, 'day');
  // watch 会自动处理保存到 localStorage
  onDateChange(selectedDate.value, selectedDate.value.format('YYYY-MM-DD'));
};

const goToLatestDate = () => {
  if (latestAvailableDate.value) {
    selectedDate.value = latestAvailableDate.value;
    // watch 会自动处理保存到 localStorage
    onDateChange(selectedDate.value, selectedDate.value.format('YYYY-MM-DD'));
  } else {
    message.warning('无法找到最新日期，请稍后再试或检查数据。');
  }
};

const openAllNewsPages = () => {
  const urls = filteredNewsList.value.map(item => item.url); // 打开当前过滤后的新闻页面
  if (urls.length === 0) {
      message.info('没有新闻可供打开。');
      return;
  }
  for (const url of urls) {
    window.open(url, '_blank');
  }
};

// --- 新增：调用 AI API 功能 ---
const callApi = async (item) => {
  if (item.loadingAiAnalysis) {
    return; // 避免重复点击
  }
  item.loadingAiAnalysis = true; // 设置加载状态
  // message.loading(`正在调用 AI API 分析：${item.title}`, 0); // 单独调用时不再显示全局加载提示

  try {
    const response = await axios.post('/ai_news/analyze', {
      date: dayjs(item.date).format('YYYY-MM-DD'), // 确保日期格式正确
      url: item.url
    });

    if (response.ai_summary !== undefined) { // 检查 ai_summary 是否存在
        item.ai_summary = response.ai_summary;
    }
    if (response.ai_json !== undefined) { // 检查 ai_json 是否存在
        item.ai_json = response.ai_json;
        item.currentAiJsonIndex = 0; // 重置 AI JSON 索引
    }
    // message.success(`“${item.title}”的 AI 分析已完成并保存。`); // 单独调用时不再显示成功提示
  } catch (error) {
    console.error('调用 AI API 失败:', error);
    // message.error(`AI 分析失败：${item.title} - ${error.response?.data?.error || error.message}`); // 单独调用时不再显示错误提示
    // Optionally, store error message in item for individual display
  } finally {
    item.loadingAiAnalysis = false; // 移除加载状态
    // message.destroy(); // 单独调用时不再销毁全局加载提示
  }
};

// --- 新增：一键调用所有筛选后新闻的API功能 ---
const callApiForAllFilteredNews = async () => {
  if (filteredNewsList.value.length === 0) {
    message.warning('没有新闻可供分析。');
    return;
  }

  batchApiLoading.value = true;
  const hide = message.loading('正在批量调用 AI API 分析所有筛选新闻...', 0); // 显示全局加载提示

  let successCount = 0;
  let failCount = 0;

  for (const item of filteredNewsList.value) {
    try {
      await callApi(item); // 调用单个新闻的API分析功能
      successCount++;
    } catch (error) {
      failCount++;
      // Errors are already logged by callApi, no need for another console.error here
    }
  }

  hide(); // 隐藏全局加载提示
  message.success(`批量AI分析完成！成功 ${successCount} 条，失败 ${failCount} 条。`);
  batchApiLoading.value = false;
};


// --- 新增：详情展开/收起功能 ---
const toggle = (url) => {
  expanded[url] = !expanded[url]; // 使用 reactive 对象直接操作
};

const expandAll = () => {
  if (filteredNewsList.value.length === 0) {
    message.warning('当前没有可展开的新闻。');
    return;
  }
  filteredNewsList.value.forEach(item => {
    expanded[item.url] = true; // 使用 reactive 对象直接操作
  });
  message.success('已展开所有新闻详情。');
};

const collapseAll = () => {
  if (filteredNewsList.value.length === 0) {
    message.warning('当前没有可收起的新闻。');
    return;
  }
  filteredNewsList.value.forEach(item => {
    expanded[item.url] = false; // 使用 reactive 对象直接操作
  });
  message.success('已收起所有新闻详情。');
};

// --- 新增：AI JSON 翻页功能 ---
const prevAiJsonEvent = (item) => {
  if (item.currentAiJsonIndex > 0) {
    item.currentAiJsonIndex--;
  }
};

const nextAiJsonEvent = (item) => {
  if (item.currentAiJsonIndex < item.ai_json.length - 1) {
    item.currentAiJsonIndex++;
  }
};

const formatAiJsonEvent = (event) => {
  if (!event) return '';
  return JSON.stringify(event, null, 2); // 格式化 JSON 以便阅读
};

// ✅【新增】打开模态框的处理器
function openTagModal(item) {
  console.log(`前端日志: 准备为新闻 “${item.title}” 添加事件...`);
  currentNewsItem.value = item;
  isTagModalVisible.value = true;
}




</script>

<style scoped>
/* 可以在这里添加组件特有的样式 */
</style>