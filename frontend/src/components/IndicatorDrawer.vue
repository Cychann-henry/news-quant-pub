<template>
  <div class="indicator-drawer-content">
    <div v-for="(group, groupName) in indicatorGroups" :key="groupName" class="indicator-group">
      <span class="group-title">{{ groupName }}:</span>
      <div class="group-items">
        <template v-for="item in group" :key="item.key || item.groupName">
          <!-- 简单指标 (如 MA) -->
          <a-checkbox
            v-if="item.key"
            :checked="modelValue.includes(item.key)"
            @change="toggleIndicator(item.key)"
          >
            {{ item.name }}
          </a-checkbox>
          <!-- 指标组 (如 MACD, BOLL) -->
          <a-checkbox
            v-else-if="item.groupName"
            :checked="isGroupChecked(item.keys)"
            @change="toggleGroup(item.keys)"
          >
            {{ item.groupName }}
          </a-checkbox>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import axios from 'axios';

const props = defineProps({
  modelValue: {
    type: Array,
    default: () => [],
  },
});
const emit = defineEmits(['update:modelValue']);

const indicatorGroups = ref({});

onMounted(async () => {
  try {
    const res = await axios.get('/api/indicators/list');
    const rawData = res.data;
    
    // [MODIFIED]: 手动重组对象顺序，强制 MA 排在第一位，并过滤掉 EMA
    const sortedData = {};
    
    // 1. 优先插入 MA
    if (rawData['MA']) {
      sortedData['MA'] = rawData['MA'];
    }
    
    // 2. 插入其余指标组 (同时排除 MA 和 EMA)
    Object.keys(rawData).forEach(key => {
      if (key !== 'MA' && key !== 'EMA') { // [NEW]: 这里增加了 && key !== 'EMA'
        sortedData[key] = rawData[key];
      }
    });

    indicatorGroups.value = sortedData;
  } catch (error) {
    console.error('获取指标列表失败:', error);
  }
});

// --- 勾选逻辑 ---
const isGroupChecked = (keys) => {
  if (!keys || keys.length === 0) return false;
  return keys.every(key => props.modelValue.includes(key));
};

const toggleIndicator = (key) => {
  const newSelected = [...props.modelValue];
  const index = newSelected.indexOf(key);
  if (index > -1) {
    newSelected.splice(index, 1);
  } else {
    newSelected.push(key);
  }
  emit('update:modelValue', newSelected);
};

const toggleGroup = (keys) => {
  const newSelected = [...props.modelValue];
  if (isGroupChecked(keys)) {
    const filtered = newSelected.filter(key => !keys.includes(key));
    emit('update:modelValue', filtered);
  } else {
    keys.forEach(key => {
      if (!newSelected.includes(key)) {
        newSelected.push(key);
      }
    });
    emit('update:modelValue', newSelected);
  }
};
</script>

<style scoped>
.indicator-drawer-content {
  width: 100%;
}
.indicator-group {
  display: flex;
  align-items: flex-start;
  margin-bottom: 12px;
}
.indicator-group:last-child {
  margin-bottom: 0;
}
.group-title {
  font-weight: bold;
  margin-right: 8px;
  white-space: nowrap;
  min-width: 80px;
  text-align: right;
  padding-top: 5px; 
}
.group-items {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  flex: 1;
}
</style>