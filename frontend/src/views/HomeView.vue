<template>
  <el-container class="h-screen">
    <el-main class="flex items-center justify-center bg-gray-50">
      <div class="w-full max-w-4xl text-center">
        <h1 class="text-4xl font-bold text-gray-800 mb-4">数据科学模型模拟器</h1>
        <p class="text-lg text-gray-500 mb-12">
          一个用于可视化和交互式探索数据科学算法的平台。
        </p>

        <el-row :gutter="30">
          <el-col :sm="12" :md="8">
            <RouterLink to="/linear-regression" class="no-underline">
              <el-card shadow="hover" class="cursor-pointer">
                <div class="text-center p-4">
                  <el-icon :size="40" color="#409EFC" class="mb-4">
                    <DataLine />
                  </el-icon>
                  <h2 class="text-lg font-semibold text-gray-700 mb-2">
                    线性回归模型
                  </h2>
                  <p class="text-xs text-gray-400">
                    通过数据点拟合出一条最佳直线。
                  </p>
                </div>
              </el-card>
            </RouterLink>
          </el-col>

          <el-col :sm="12" :md="8">
             <el-card body-style="display: flex; align-items: center; justify-content: center; height: 100%; min-height: 180px; background-color: #fafafa;">
                <span class="text-gray-400">更多模型待添加...</span>
            </el-card>
          </el-col>
        </el-row>
      </div>
    </el-main>
  </el-container>
</template>

<script setup lang="ts">
import { RouterLink } from 'vue-router';
// 图标已在 main.ts 全局注册，可以直接使用
</script>

<style scoped>

</style>