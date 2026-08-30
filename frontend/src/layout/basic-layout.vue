<template>
  <div class="basic-layout">
    <a-layout>
      <a-layout-header class="header">

        <GlobalHeader @headerChange="onHeaderChange" />   

      </a-layout-header>
      <a-layout-content style="padding: 0 50px">
        <a-breadcrumb style="margin: 16px 0">
          <a-breadcrumb-item>Home</a-breadcrumb-item>
          <a-breadcrumb-item>List</a-breadcrumb-item>
          <a-breadcrumb-item>App</a-breadcrumb-item>
        </a-breadcrumb>
        <a-layout style="padding: 24px 0; background: #fff">
          <a-layout-sider width="250" style="background: #fff">
            <Menu v-if="currentHeaderKey === '/home'" />
            <MenuDashBoard v-else-if="currentHeaderKey === '/dashboard'" 
             :prefix="currentHeaderKey"/> <!-- ✅ 传入当前 header 路由 -->
            <MenuNews v-else-if="currentHeaderKey === '/news'" 
             :prefix="currentHeaderKey"/> <!-- ✅ 传入当前 header 路由 -->
             <Menu v-else />
          </a-layout-sider>
          <a-layout-content :style="{ padding: '0 24px', minHeight: '560px' }">
            <router-view/>
          </a-layout-content>
        </a-layout>
      </a-layout-content>
      <a-layout-footer style="text-align: center">
        Ant Design ©2018 Created by Ant UED
      </a-layout-footer>
    </a-layout>
  </div>
</template>

<script setup>
import GlobalHeader from '../components/GlobalHeader.vue';
import Menu from '@/components/Menu.vue';
import { ref , onMounted , computed , watch} from 'vue';
import MenuDashBoard from '@/components/MenuDashBoard.vue';
import MenuNews from '@/components/MenuNews.vue';
import { useRoute } from 'vue-router';

const route = useRoute();



const currentHeaderKey = ref('/home'); // 初始默认 header 项，从GlobalHeader接受？
watch(
  () => route.path,
  (path) => {
    // 直接取前一级路径，例如 /dashboard/chart → /dashboard
    const base = '/' + path.split('/')[1];
    currentHeaderKey.value = base;
    console.log('currentHeaderKey:', base);
  },
  { immediate: true }
);
const onHeaderChange = (key) => { //这个事件，似乎是header中，defineemit声明出来的。
  currentHeaderKey.value = key;
  console.log("layout收到路由：",key)
};




</script>

<style scoped>
.footer {
  background: #efefef;
  text-align: center;
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 16px;
}
.header{
  background: #efefef;
}
</style>
