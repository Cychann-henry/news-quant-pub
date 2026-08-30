<template>
  <div id="GlobalHeader">
    <a-row>
      <a-col flex="100px"></a-col>
      <a-col flex="auto">
        <a-layout-header class="custom-header">
          <a-menu v-model:selectedKeys="current" mode="horizontal" :items="items" @click="handleMenuClick" />
        </a-layout-header>
      </a-col>
    </a-row>
  </div>
</template>

<script setup>
import { h, ref } from 'vue';
import { useRouter } from 'vue-router';
import { HomeOutlined, ReadOutlined, DatabaseOutlined, AppstoreOutlined, LinkOutlined } from '@ant-design/icons-vue';

const router = useRouter();
const current = ref([router.currentRoute.value.path]);
const emit = defineEmits(['headerChange']);


const handleMenuClick = ({ key }) => {
  if (key.startsWith('/')) {
    router.push(key);
    console.log("header中推送路由：",key);
    emit('headerChange', key); // ✅ 通知外部 header key 改变了
  }
};

// 监听路由变化，更新当前菜单选中状态
router.afterEach((to) => {
  current.value = [to.path];
});

const items = ref([
  {
    key: '/home',
    icon: () => h(HomeOutlined),
    label: '首页',
    title: '首页',
  },
  {
    key: '/news',
    icon: () => h(ReadOutlined),
    label: '新闻',
    title: '新闻',
  },
  {
    key: '/raw-data',
    icon: () => h(DatabaseOutlined),
    label: '原始数据',
    title: '原始数据',
    children: [
      {
        key: '/raw-data/1',
        label: '数据集 1',
        title: '数据集 1',
      },
      {
        key: '/raw-data/2',
        label: '数据集 2',
        title: '数据集 2',
      },
    ],
  },
  {
    key: '/dashboard',
    icon: () => h(AppstoreOutlined),
    label: '综合页',
    title: '综合页',
  },
  {
    key: 'external',
    icon: () => h(LinkOutlined),
    label: h(
      'a',
      {
        href: 'https://example.com',
        target: '_blank',
      },
      '外部链接'
    ),
    title: '外部链接',
  }
]);


</script>

<style scoped>
.custom-header {
  background-color: white !important;
  padding-inline: 50px;
  height: 64px;
  line-height: 64px;
}
</style>
