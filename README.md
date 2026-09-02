# News Quant Public

News Quant Public 是一套可离线运行的新闻与股票数据看板，包含原项目的完整 Vue 3 / Vite 前端结构，以及与页面接口契约一致的 Flask 演示后端。

公开版保留页面、组件、路由、图表、交互、状态流转、后端分层和测试。默认行情、财报、新闻、股票池与回测记录由确定性的本地演示数据生成。

## 页面展示

下面的画面来自完整项目通过`system/run.py`启动后的实际运行，新闻、事件和股票记录均读取现有PostgreSQL数据。公开仓库继续提供可离线运行的合成数据实现；本节用真实系统画面说明完整路由、交互深度和实际数据形态。

### 1. 新闻筛选与 AI 加工

![完整新闻路由、真实新闻长列表，以及展开后的 AI 摘要和事件字段](docs/images/01-news-filter-ai.png)

截图保留顶部导航、侧栏路由与完整新闻长列表。2025-10-28共有80条真实记录，点赞阈值设为70后保留28条；展开条目后继续查看AI摘要与事件字段，使“先缩短阅读范围，再加工重点信息”的使用路径直接可见。

### 2. 事件工作台

![事件路由中按主题组织的真实报道、新闻摘要与事件说明](docs/images/02-event-workspace.png)

事件页以“二十届四中全会”为例，将三条真实报道归入同一主题，支持事件筛选、标题与内容搜索、摘要维护和多选操作。新闻筛选负责发现值得关注的内容，事件路由将跨日期信息组织为可以继续回看的线索。

### 3. 市场分析工作台

![平安银行真实行情、打开的指标抽屉，以及 BOLL、MACD、RSI 和成交量副图](docs/images/03-market-analysis.png)

市场页统一承载个股、指数和ETF的行情查看。完成指标增量计算后，截图使用更新至2026-09-01的平安银行真实历史行情；指标抽屉选中MA5/10/20、BOLL、MACD(12,26,9)、RSI6和成交量，并切换到近一年区间。用户还可以调整指标组合、切换时间区间，并把标的加入股票池。

## 功能

- 股票、指数、ETF K 线与成交量图表
- MA、EMA、MACD、BOLL、KDJ、RSI 指标叠加
- 公司概览与财务报表组件
- 新闻列表、事件标签、摘要、批注和事件管理
- 股票池增删改查
- 股票筛选结果与详情联动
- Vite 开发代理与 Flask 生产静态文件托管
- 可替换的数据 Provider 边界

## 架构

```mermaid
flowchart LR
    Browser[Vue 3 / Vite] -->|/api| API[Flask Blueprints]
    API --> Provider[MarketDataProvider]
    Provider --> Demo[Deterministic DemoProvider]
    API --> State[In-memory CRUD state]
    Build[frontend/dist] --> API
```

生产数据接入时，只需实现 `backend/providers/base.py` 中的数据边界，并在应用工厂中注入。页面接口和组件无需改写。

## 项目结构

```text
news-quant/
├── backend/
│   ├── app.py                 # Flask 应用工厂与前端托管
│   ├── providers/
│   │   ├── base.py            # 数据 Provider 协议
│   │   └── demo.py            # 离线合成数据与内存状态
│   ├── routes/
│   │   ├── market.py          # 行情、指标、筛选、回测
│   │   ├── news.py            # 新闻与事件
│   │   └── portfolio.py       # 股票池
│   └── tests/
├── frontend/
│   ├── src/components/        # 原 Vue 组件体系
│   ├── src/composables/       # 图表与财报组合逻辑
│   ├── src/config/            # 字段映射
│   ├── src/layout/            # 页面布局
│   ├── src/router/            # Vue Router
│   └── vite.config.js
├── requirements.txt
└── requirements-dev.txt
```

## 本地运行

要求：Python 3.10+、Node.js 20+。

后端：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m backend.app
```

另开终端运行前端：

```powershell
cd frontend
npm install
npm run dev
```

浏览器访问 `http://127.0.0.1:5174`。Vite 会把 `/api` 转发到 `http://127.0.0.1:5000`。

## 单进程生产预览

```powershell
cd frontend
npm install
npm run build
cd ..
python -m backend.app
```

构建完成后，Flask 会在 `http://127.0.0.1:5000` 提供前端和 API。

## 测试

```powershell
python -m pytest backend/tests
cd frontend
npm run build
```

健康检查：`GET /api/health`。

## 公开边界

仓库包含：

- 前端页面、Vue 组件、路由、图表与交互代码
- Flask API 架构、Blueprint 和 Provider 接口
- 完整可用的离线演示实现
- 合成数据下的接口测试

仓库不包含：

- 生产 API 地址、密钥、Cookie、Token 和账号信息
- 爬虫、采集器、反爬参数和数据获取实现
- 数据库连接、表结构映射和内部服务配置
- 可查询的真实新闻、行情、财报、因子和回测数据集；README只保留少量经过选择的真实页面截图
- 本机绝对路径、服务器路径和私有仓库信息
- GP 因子表达式、组合权重与研究配置

所有默认数据均为合成演示数据，不构成投资建议。

## License

MIT
