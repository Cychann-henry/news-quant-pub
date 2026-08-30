# News Quant Public

News Quant Public 是一套可离线运行的新闻与股票数据看板，包含原项目的完整 Vue 3 / Vite 前端结构，以及与页面接口契约一致的 Flask 演示后端。

公开版保留页面、组件、路由、图表、交互、状态流转、后端分层和测试。默认行情、财报、新闻、股票池与回测记录由确定性的本地演示数据生成。

## 功能

- 股票、指数、ETF K 线与成交量图表
- MA、EMA、MACD、BOLL、KDJ、RSI 指标叠加
- 公司概览与财务报表组件
- 新闻列表、事件标签、摘要、批注和事件管理
- 股票池增删改查
- 股票筛选结果与详情联动
- 回测排行榜、归因分析和逐笔交易详情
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
- 真实新闻、行情、财报、因子和回测数据库
- 本机绝对路径、服务器路径和私有仓库信息
- GP 因子表达式、组合权重与研究配置

所有默认数据均为合成演示数据，不构成投资建议。

## License

MIT