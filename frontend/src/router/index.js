import { createRouter, createWebHistory } from 'vue-router';

import HelloWorld from '@/components/HelloWorld.vue';
import ChartsOverView from '@/components/ChartsOverView.vue';
import BasicLayout from '@/layout/basic-layout.vue'; 
import News from '@/components/News.vue';
import EventManager from '@/components/EventManager.vue';
import NewsAction from '@/components/NewsAction.vue';
import ChartsIndex from '@/components/ChartsIndex.vue';
import StockPoolManager from '@/components/StockPoolManager.vue';
import BacktestLeaderboard from '@/components/BacktestLeaderboard.vue';
import StockScreener from '@/components/StockScreener.vue'; // 引入新组件
import ChartsETF from '@/components/ChartsETF.vue'; // [新增] 引入 ETF 组件
import HomeView from '@/views/HomeView.vue';
import LinearRegressionView from '@/views/LinearRegressionView.vue';
import PublicDataInfo from '@/views/PublicDataInfo.vue';

const routes = [
  {
    path: '/',
    children: [
      {
        path: '',
        redirect: '/home',
      },
      {
        path: 'home',
        component: HomeView,
      },
      {
        path: 'linear-regression',
        component: LinearRegressionView,
      },
      {
        path: 'news',
        children: [
          {
            path:"",
            component:News,
          },
          {
            path: 'thepaper',
            component: News,
          },
          {
            path: 'event',
            component: EventManager,
          },
          {
            path: 'other',
            component: NewsAction,
          }
        ]
      },
      {
        path: 'raw-data/:dataset?',
        component: PublicDataInfo,
      },
      {
        path: 'dashboard',
        children: [
          {
            path:"",
            component:ChartsOverView,
          },
          {
            path: 'chart',
            component: ChartsOverView,
          },
          {
            path: 'stockpools',
            component: StockPoolManager,
          },
          // --- 新增: 回测路由 ---
          {
            path: 'backtest',
            component: BacktestLeaderboard,
          },
	  { 
            path: 'screener', 
            component: StockScreener 
          },
          // --------------------
          {
            path: 'index',
            component: ChartsIndex,
          },
          // [新增] ETF 路由
          {
            path: 'etf',
            component: ChartsETF,
          },
          {
            path: 'other',
            component: HelloWorld,
          }
        ]
      }
    ]
  }
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

export default router;