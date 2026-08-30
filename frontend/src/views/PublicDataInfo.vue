<template>
  <main class="data-info">
    <a-card title="公开数据接口说明" :bordered="false">
      <a-alert
        type="info"
        show-icon
        message="当前仓库使用离线合成数据"
        description="页面数据由 Flask DemoProvider 生成。生产 API、采集器、数据库和私有数据文件未包含在公开项目中。"
      />
      <a-steps class="flow" :current="3" :items="steps" />
      <a-descriptions bordered :column="1" title="可替换边界">
        <a-descriptions-item label="前端契约">所有页面统一调用 /api</a-descriptions-item>
        <a-descriptions-item label="后端路由">Flask Blueprints 负责新闻、市场和股票池接口</a-descriptions-item>
        <a-descriptions-item label="数据适配">backend/providers/base.py 定义公开 Provider 协议</a-descriptions-item>
        <a-descriptions-item label="演示实现">backend/providers/demo.py 提供确定性合成数据</a-descriptions-item>
      </a-descriptions>
    </a-card>
  </main>
</template>

<script setup>
const steps = [
  { title: 'Vue 页面', description: '组件与图表' },
  { title: 'HTTP API', description: '稳定接口契约' },
  { title: 'Provider', description: '可替换数据边界' },
  { title: 'Demo', description: '本地合成数据' },
]
</script>

<style scoped>
.data-info { padding: 28px; }
.flow { margin: 32px 0; }
</style>