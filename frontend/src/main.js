//import './assets/main.css'

import { createApp } from 'vue'
import App from './App.vue'
import router from './router'
import Antd from 'ant-design-vue';
import 'ant-design-vue/dist/reset.css';
import ElementPlus from 'element-plus';
import 'element-plus/dist/index.css';

// 2. 引入 Element Plus 全部图标
import * as ElementPlusIconsVue from '@element-plus/icons-vue';

// --- V7 修复: ECharts 5+ 按需引入 ---
// 1. 导入 ECharts 核心
import * as echarts from 'echarts/core';

// 2. 导入渲染器 (这是修复 getContext 错误的关键)
import { CanvasRenderer } from 'echarts/renderers';

// 3. 导入您需要用的图表
import {
  TreemapChart,     // 财报图解 (Treemap)
  CandlestickChart, // K线图 (Candlestick)
  LineChart,        // 折线图 (MA, 指标等)
  BarChart          // 柱状图 (成交量)
} from 'echarts/charts';

// 4. 导入您需要用的组件
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent,
  MarkLineComponent
} from 'echarts/components';

// 5. 注册 ECharts 模块
echarts.use([
  CanvasRenderer,
  TreemapChart,
  CandlestickChart,
  LineChart,
  BarChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent,
  DataZoomComponent,
  MarkLineComponent
]);
// --- ECharts 修复结束 ---


const app = createApp(App)

for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component);
}

app.use(ElementPlus);
app.use(router)

app.use(Antd).mount('#app');