"""Deterministic in-memory demo provider.

All records in this module are synthetic and generated offline.
"""

from __future__ import annotations

from copy import deepcopy
from datetime import date, timedelta
from math import cos, sin
from typing import Any


class DemoProvider:
    def __init__(self) -> None:
        self._stocks = [
            {"dm": "600000", "mc": "浦发示例"},
            {"dm": "000001", "mc": "平安示例"},
            {"dm": "300001", "mc": "成长示例"},
            {"dm": "688001", "mc": "科创示例"},
        ]
        self._indices = [
            {"dm": "000001.SH", "mc": "上证示例指数"},
            {"dm": "399001.SZ", "mc": "深证示例指数"},
            {"dm": "000300.SH", "mc": "沪深示例指数"},
        ]
        self._etfs = [
            {"code": "510300", "name": "宽基示例 ETF"},
            {"code": "588000", "name": "科创示例 ETF"},
            {"code": "159915", "name": "成长示例 ETF"},
        ]
        self._events = [
            {"id": 1, "name": "宏观观察", "summary_md": "### 演示摘要\n\n这里展示事件聚合与编辑流程。"},
            {"id": 2, "name": "行业动态", "summary_md": "### 演示摘要\n\n数据均为本地生成。"},
        ]
        self._news = [
            {
                "id": 1,
                "date": "2026-08-28",
                "title": "公开演示：市场成交保持活跃",
                "likes": 132,
                "source": "Demo Newswire",
                "url": "https://example.com/demo/market-volume",
                "content": "这是一条用于演示新闻列表、标签和批注交互的合成新闻。",
                "tags": ["宏观观察"],
                "comment": "",
                "ai_summary": "演示摘要：成交活跃，页面展示链路正常。",
            },
            {
                "id": 2,
                "date": "2026-08-27",
                "title": "公开演示：行业景气指标更新",
                "likes": 84,
                "source": "Demo Newswire",
                "url": "https://example.com/demo/industry-update",
                "content": "演示内容不对应真实投资信息。",
                "tags": ["行业动态"],
                "comment": "",
                "ai_summary": "演示摘要：行业指标已更新。",
            },
        ]
        self._pools = [
            {"pool_id": 1, "name": "重点观察", "description": "本地演示股票池"},
            {"pool_id": 2, "name": "候选标的", "description": "演示增删改查"},
        ]
        self._pool_entries: dict[int, set[str]] = {1: {"600000", "000001"}, 2: {"300001"}}
        self._backtests = self._make_backtests()

    @staticmethod
    def _trading_days(count: int = 180) -> list[str]:
        current = date(2026, 8, 28)
        values: list[str] = []
        while len(values) < count:
            if current.weekday() < 5:
                values.append(current.isoformat())
            current -= timedelta(days=1)
        return list(reversed(values))

    def stock_list(self) -> list[dict[str, str]]:
        return deepcopy(self._stocks)

    def index_list(self) -> list[dict[str, str]]:
        return deepcopy(self._indices)

    def etf_list(self) -> list[dict[str, str]]:
        return deepcopy(self._etfs)

    def chart_data(self, code: str, asset_type: str = "stock") -> list[dict[str, Any]]:
        seed = sum(ord(ch) for ch in code) % 17
        scale = {"stock": 1.0, "index": 85.0, "etf": 0.35}.get(asset_type, 1.0)
        base = (16.0 + seed) * scale
        rows: list[dict[str, Any]] = []
        previous = base
        for i, day in enumerate(self._trading_days()):
            drift = i * 0.028 * scale
            wave = (sin((i + seed) / 8.5) * 1.3 + cos((i + seed) / 19.0) * 0.8) * scale
            close = max(scale, base + drift + wave)
            open_price = previous + sin(i * 1.7 + seed) * 0.22 * scale
            high = max(open_price, close) + (0.35 + abs(sin(i))) * scale
            low = min(open_price, close) - (0.32 + abs(cos(i))) * scale
            pct_change = ((close / previous) - 1) * 100 if previous else 0
            rows.append(
                {
                    "trade_date": day,
                    "open_price": round(open_price, 3),
                    "close_price": round(close, 3),
                    "high_price": round(high, 3),
                    "low_price": round(max(0.01, low), 3),
                    "volume": int(750_000 + (i % 23) * 41_000 + abs(sin(i / 4)) * 500_000),
                    "amount": round(close * (750_000 + (i % 23) * 41_000), 2),
                    "pct_change": round(pct_change, 3),
                }
            )
            previous = close
        return rows

    @staticmethod
    def _rolling_mean(values: list[float], index: int, window: int) -> float:
        start = max(0, index - window + 1)
        subset = values[start : index + 1]
        return sum(subset) / len(subset)

    def indicator_data(self, code: str, asset_type: str = "stock") -> list[dict[str, Any]]:
        base_rows = self.chart_data(code, asset_type)
        closes = [float(row["close_price"]) for row in base_rows]
        result: list[dict[str, Any]] = []
        ema12 = closes[0]
        ema26 = closes[0]
        dea = 0.0
        for i, row in enumerate(base_rows):
            close = closes[i]
            ema12 = close * (2 / 13) + ema12 * (11 / 13)
            ema26 = close * (2 / 27) + ema26 * (25 / 27)
            diff = ema12 - ema26
            dea = diff * (2 / 10) + dea * (8 / 10)
            mid = self._rolling_mean(closes, i, 20)
            recent = closes[max(0, i - 19) : i + 1]
            variance = sum((value - mid) ** 2 for value in recent) / len(recent)
            std = variance**0.5
            phase = (i + sum(ord(ch) for ch in code)) / 7
            result.append(
                {
                    "trade_date": row["trade_date"],
                    **{f"ma{window}": round(self._rolling_mean(closes, i, window), 3) for window in (5, 10, 20, 30, 60, 120, 250)},
                    "ema12": round(ema12, 3),
                    "ema26": round(ema26, 3),
                    "macd_diff_12_26_9": round(diff, 4),
                    "macd_dea_12_26_9": round(dea, 4),
                    "macd_bar_12_26_9": round((diff - dea) * 2, 4),
                    "boll_mid": round(mid, 3),
                    "boll_upper": round(mid + 2 * std, 3),
                    "boll_lower": round(mid - 2 * std, 3),
                    "kdj_k": round(50 + sin(phase) * 28, 3),
                    "kdj_d": round(50 + sin(phase - 0.45) * 23, 3),
                    "kdj_j": round(50 + sin(phase + 0.35) * 34, 3),
                    "rsi_6": round(50 + sin(phase * 0.8) * 32, 3),
                    "rsi_12": round(50 + sin(phase * 0.55) * 25, 3),
                    "rsi_24": round(50 + sin(phase * 0.35) * 18, 3),
                }
            )
        return result

    def factor_data(self, code: str, key: str) -> list[dict[str, Any]]:
        # Generic display metrics only; no proprietary factor recipe is included.
        phase = (sum(ord(ch) for ch in code + key) % 19) / 5
        return [
            {"trade_date": day, "value": round(sin(i / 11 + phase) + cos(i / 29) * 0.35, 5)}
            for i, day in enumerate(self._trading_days())
        ]

    def company_data(self, code: str) -> dict[str, Any]:
        name = next((item["mc"] for item in self._stocks if item["dm"] == code), "示例公司")
        return {
            "details": {"股票代码": code, "公司名称": name, "行业": "公开演示行业", "上市日期": "2020-01-01"},
            "balance_sheet": [
                {"jzrq": "2025-12-31", "资产总计": 128.4, "负债合计": 54.1, "所有者权益": 74.3},
                {"jzrq": "2024-12-31", "资产总计": 116.2, "负债合计": 51.8, "所有者权益": 64.4},
            ],
            "income_statement": [
                {"jzrq": "2025-12-31", "营业收入": 68.2, "营业利润": 13.6, "净利润": 10.8},
                {"jzrq": "2024-12-31", "营业收入": 61.5, "营业利润": 11.4, "净利润": 9.2},
            ],
            "cash_flow_statement": [
                {"jzrq": "2025-12-31", "经营活动现金流": 12.1, "投资活动现金流": -5.8, "筹资活动现金流": -1.7}
            ],
            "financial_ratios": [{"jzrq": "2025-12-31", "资产负债率": 42.13, "净资产收益率": 15.56}],
            "financial_indicators": [
                {"date": "2025-12-31", "roe": 15.56, "gross_margin": 36.8, "net_margin": 15.84}
            ],
            "capital_structure": [{"bdrq": "2025-12-31", "zgb": 10.0, "ltgb": 8.7}],
        }

    def events(self) -> list[dict[str, Any]]:
        return deepcopy(self._events)

    def create_event(self, name: str) -> dict[str, Any]:
        existing = next((item for item in self._events if item["name"] == name), None)
        if existing:
            return deepcopy(existing)
        event = {"id": max((item["id"] for item in self._events), default=0) + 1, "name": name, "summary_md": ""}
        self._events.append(event)
        return deepcopy(event)

    def update_event(self, name: str, summary_md: str) -> dict[str, Any] | None:
        event = next((item for item in self._events if item["name"] == name), None)
        if event:
            event["summary_md"] = summary_md
            return deepcopy(event)
        return None

    def delete_event(self, name: str) -> bool:
        before = len(self._events)
        self._events = [item for item in self._events if item["name"] != name]
        for item in self._news:
            item["tags"] = [tag for tag in item["tags"] if tag != name]
        return len(self._events) < before

    def news(self, day: str | None = None, url: str | None = None) -> list[dict[str, Any]]:
        items = self._news
        if day:
            items = [item for item in items if item["date"] == day]
        if url:
            items = [item for item in items if item["url"] == url]
        return deepcopy(items)

    def tag_news(self, name: str, url: str) -> bool:
        item = next((value for value in self._news if value["url"] == url), None)
        if not item:
            return False
        if name not in item["tags"]:
            item["tags"].append(name)
        return True

    def untag_news(self, name: str, url: str) -> bool:
        item = next((value for value in self._news if value["url"] == url), None)
        if not item:
            return False
        item["tags"] = [tag for tag in item["tags"] if tag != name]
        return True

    def set_news_comment(self, url: str, comment: str) -> dict[str, Any] | None:
        item = next((value for value in self._news if value["url"] == url), None)
        if item:
            item["comment"] = comment
            return deepcopy(item)
        return None

    def pools(self) -> list[dict[str, Any]]:
        return deepcopy(self._pools)

    def create_pool(self, name: str, description: str = "") -> dict[str, Any]:
        pool = {"pool_id": max((item["pool_id"] for item in self._pools), default=0) + 1, "name": name, "description": description}
        self._pools.append(pool)
        self._pool_entries[pool["pool_id"]] = set()
        return deepcopy(pool)

    def update_pool(self, pool_id: int, payload: dict[str, Any]) -> dict[str, Any] | None:
        pool = next((item for item in self._pools if item["pool_id"] == pool_id), None)
        if pool:
            pool.update({key: payload[key] for key in ("name", "description") if key in payload})
            return deepcopy(pool)
        return None

    def delete_pool(self, pool_id: int) -> bool:
        before = len(self._pools)
        self._pools = [item for item in self._pools if item["pool_id"] != pool_id]
        self._pool_entries.pop(pool_id, None)
        return len(self._pools) < before

    def pool_stocks(self, pool_id: int) -> list[dict[str, Any]]:
        codes = self._pool_entries.get(pool_id, set())
        return [
            {**stock, "stock_code": stock["dm"], "stock_name": stock["mc"]}
            for stock in self._stocks
            if stock["dm"] in codes
        ]

    def add_to_pools(self, stock_code: str, pool_ids: list[int]) -> None:
        for pool_id in pool_ids:
            self._pool_entries.setdefault(int(pool_id), set()).add(stock_code)

    def remove_from_pool(self, pool_id: int, stock_code: str) -> None:
        self._pool_entries.setdefault(pool_id, set()).discard(stock_code)

    @staticmethod
    def _make_backtests() -> list[dict[str, Any]]:
        values = [12.6, 8.4, -3.1, 17.9]
        codes = ["600000", "000001", "300001", "688001"]
        industries = ["金融示例", "金融示例", "科技示例", "制造示例"]
        return [
            {
                "id": i + 1,
                "strategy_name": "公开示例策略",
                "stock_code": code,
                "industry": industries[i],
                "return_rate": values[i],
                "win_rate": 55.0 + i * 4.2,
                "max_drawdown": -(4.5 + i * 1.1),
                "trade_count": 4 + i,
                "start_date": "2026-02-02",
                "end_date": "2026-08-28",
                "created_at": "2026-08-29 09:30:00",
                "is_snapshot": False,
                "snapshot_date": None,
                "note": "synthetic demo",
            }
            for i, code in enumerate(codes)
        ]

    def backtests(self) -> list[dict[str, Any]]:
        return deepcopy(self._backtests)

    def delete_backtest(self, record_id: int) -> bool:
        before = len(self._backtests)
        self._backtests = [item for item in self._backtests if item["id"] != record_id]
        return len(self._backtests) < before

    def backtest_detail(self, record_id: int) -> dict[str, Any] | None:
        record = next((item for item in self._backtests if item["id"] == record_id), None)
        if not record:
            return None
        code = record["stock_code"]
        prices = self.chart_data(code)
        positions = [25, 58, 91, 132]
        trades = []
        for index, position in enumerate(positions):
            row = prices[position]
            is_buy = index % 2 == 0
            trades.append(
                {
                    "trade_date": row["trade_date"],
                    "trade_type": "BUY" if is_buy else "SELL",
                    "price": row["close_price"],
                    "size": 1000,
                    "pnl": None if is_buy else round(0.035 + index * 0.004, 4),
                    "mae": None if is_buy else -0.021,
                    "mfe": None if is_buy else 0.068,
                    "duration": None if is_buy else 33,
                    "extra_info": "synthetic demo trade",
                }
            )
        return {"record": deepcopy(record), "trades": trades}