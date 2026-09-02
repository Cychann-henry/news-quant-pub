from backend import create_app


def client():
    return create_app(testing=True).test_client()


def test_health_and_market_contracts():
    api = client()
    assert api.get("/api/health").get_json()["mode"] == "public-demo"
    assert len(api.get("/api/stock_list").get_json()) >= 4
    chart = api.get("/api/query_chart_data?code=600000").get_json()
    indicators = api.get("/api/indicators/data?code=600000").get_json()
    assert len(chart) == len(indicators) == 180
    assert {"trade_date", "open_price", "close_price", "high_price", "low_price", "volume"} <= chart[0].keys()
    assert {"ma5", "macd_diff_12_26_9", "boll_mid", "kdj_k"} <= indicators[-1].keys()


def test_news_crud_contract():
    api = client()
    created = api.post("/api/event", json={"name": "测试事件"})
    assert created.status_code == 201
    assert any(item["name"] == "测试事件" for item in api.get("/api/events").get_json())
    assert api.put("/api/event", json={"name": "测试事件", "summary_md": "demo"}).status_code == 200
    assert api.delete("/api/event/测试事件").status_code == 200
    news = api.get("/api/news/list?date=2026-08-28").get_json()
    assert news and news[0]["likes"] >= 70


def test_portfolio_and_backtest_contracts():
    api = client()
    pool = api.post("/api/stock_pools", json={"name": "测试池"}).get_json()
    assert api.post("/api/stock_pools/entries", json={"stock_code": "600000", "pool_ids": [pool["pool_id"]]}).status_code == 200
    assert api.get(f"/api/stock_pools/{pool['pool_id']}/stocks").get_json()[0]["stock_code"] == "600000"
    rows = api.get("/api/backtest/leaderboard?strategy_name=公开示例策略").get_json()
    assert rows and api.get(f"/api/backtest/detail?record_id={rows[0]['id']}").get_json()["trades"]