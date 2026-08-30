import pytest

from backend import create_app


@pytest.fixture()
def api():
    return create_app(testing=True).test_client()


@pytest.mark.parametrize(
    "path",
    [
        "/api/index_list",
        "/api/etf/list",
        "/api/query_index_chart_data?code=000001.SH",
        "/api/etf/chart_data?code=510300",
        "/api/index_indicators/data?code=000001.SH",
        "/api/etf/indicators/data?code=510300",
        "/api/indicators/list",
        "/api/factors/list",
        "/api/factors/data?code=600000&key=demo_momentum",
        "/api/company_comprehensive_data?code=600000",
        "/api/scanner/strategies",
        "/api/backtest/strategies",
        "/api/backtest/industries?strategy_name=公开示例策略",
        "/api/backtest/analysis?strategy_name=公开示例策略",
        "/api/news_tags",
        "/api/news/list?date=2026-08-28",
    ],
)
def test_frontend_get_contracts(api, path):
    response = api.get(path)
    assert response.status_code == 200, path
    assert response.is_json, path


def test_scanner_and_news_analysis_contracts(api):
    scanner = api.post("/api/scanner/run_strategy", json={"strategy": "trend_demo"}).get_json()
    assert scanner["count"] == len(scanner["data"])
    analysis = api.post(
        "/api/ai_news/analyze",
        json={"url": "https://example.com/demo/market-volume"},
    ).get_json()
    assert analysis["provider"] == "local-demo"
    assert analysis["ai_summary"]