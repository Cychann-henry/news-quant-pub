<template>
  <div style="width: 256px">
    <a-menu
      v-model:openKeys="state.openKeys"
      v-model:selectedKeys="state.selectedKeys"
      mode="inline"
      theme="light"
      :inline-collapsed="state.collapsed"
      :items="items"
      @click="handleClick"
    ></a-menu>
  </div>
</template>
<script setup>
import { reactive, watch, h } from 'vue';
import {
  PieChartOutlined,
  MailOutlined,
  DesktopOutlined,
  InboxOutlined,
  AppstoreOutlined,
} from '@ant-design/icons-vue';
const state = reactive({
  collapsed: false,
  selectedKeys: ['1'],
  openKeys: ['sub1'],
  preOpenKeys: ['sub1'],
});

//路由逻辑
import { useRouter } from 'vue-router';
const router = useRouter();

const props=defineProps(["prefix"]);
const handleClick = ({ key }) => {
  const fullPath = `${props.prefix}/${key}`; // 例如 /dashboard/chart
  console.log("muneDashBoard推送路由：",fullPath)
  router.push(fullPath);
};


const items = reactive([
  {
    key: 'thepaper',
    icon: () => h(PieChartOutlined),
    label: '澎湃新闻',
    title: 'Option 1',
  },
  {
    key: 'event',
    icon: () => h(DesktopOutlined),
    label: '事件分类',
    title: 'Option 2',
  },
  {
    key: 'other',
    icon: () => h(InboxOutlined),
    label: 'API调试',
    title: 'Option 3',
  },
  {
    key: 'sub1',
    icon: () => h(MailOutlined),
    label: 'Navigation One',
    title: 'Navigation One',
    children: [
      {
        key: '5',
        label: 'Option 5',
        title: 'Option 5',
      },
      {
        key: '6',
        label: 'Option 6',
        title: 'Option 6',
      },
      {
        key: '7',
        label: 'Option 7',
        title: 'Option 7',
      },
      {
        key: '8',
        label: 'Option 8',
        title: 'Option 8',
      },
    ],
  },
  {
    key: 'sub2',
    icon: () => h(AppstoreOutlined),
    label: 'Navigation Two',
    title: 'Navigation Two',
    children: [
      {
        key: '9',
        label: 'Option 9',
        title: 'Option 9',
      },
      {
        key: '10',
        label: 'Option 10',
        title: 'Option 10',
      },
      {
        key: 'sub3',
        label: 'Submenu',
        title: 'Submenu',
        children: [
          {
            key: '11',
            label: 'Option 11',
            title: 'Option 11',
          },
          {
            key: '12',
            label: 'Option 12',
            title: 'Option 12',
          },
        ],
      },
    ],
  },
]);
watch(
  () => state.openKeys,
  (_val, oldVal) => {
    state.preOpenKeys = oldVal;
  },
);

</script>