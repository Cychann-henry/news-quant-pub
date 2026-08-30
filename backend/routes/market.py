from flask import Blueprint, current_app, jsonify, request

market_bp = Blueprint("market", __name__)


def provider():
    return current_app.extensions["demo_provider"]


@market_bp.get("/health")
def health():
    return {"status": "ok", "mode": "public-demo", "data": "synthetic"}


@market_bp.get("/stock_list")
def stock_list():
    return jsonify(provider().stock_list())


@market_bp.get("/index_list")
def index_list():
    return jsonify(provider().index_list())


@market_bp.get("/etf/list")
def etf_list():
    return jsonify(provider().etf_list())


@market_bp.get("/query_chart_data")
def stock_chart():
    return jsonify(provider().chart_data(request.args.get("code", "600000"), "stock"))


@market_bp.get("/query_index_chart_data")
def index_chart():
    return jsonify(provider().chart_data(request.args.get("code", "000001.SH"), "index"))


@market_bp.get("/etf/chart_data")
def etf_chart():
    return jsonify(provider().chart_data(request.args.get("code", "510300"), "etf"))


@market_bp.get("/indicators/list")
def indicators_list():
    return jsonify([
        {"key": "ma", "name": "移动平均线"},
        {"key": "macd", "name": "MACD"},
        {"key": "boll", "name": "布林带"},
        {"key": "kdj", "name": "KDJ"},
        {"key": "rsi", "name": "RSI"},
    ])


@market_bp.get("/indicators/data")
def stock_indicators():
    return jsonify(provider().indicator_data(request.args.get("code", "600000"), "stock"))


@market_bp.get("/index_indicators/data")
def index_indicators():
    return jsonify(provider().indicator_data(request.args.get("code", "000001.SH"), "index"))


@market_bp.get("/etf/indicators/data")
def etf_indicators():
    return jsonify(provider().indicator_data(request.args.get("code", "510300"), "etf"))


@market_bp.get("/factors/list")
def factors_list():
    return jsonify([
        {"key": "demo_momentum", "name": "演示动量序列"},
        {"key": "demo_stability", "name": "演示稳定性序列"},
    ])


@market_bp.get("/factors/data")
def factors_data():
    return jsonify(provider().factor_data(request.args.get("code", "600000"), request.args.get("key", "demo_momentum")))


@market_bp.get("/company_comprehensive_data")
def company_data():
    return jsonify(provider().company_data(request.args.get("code", "600000")))


@market_bp.get("/scanner/strategies")
def scanner_strategies():
    return jsonify([
        {"key": "trend_demo", "name": "趋势演示", "description": "基于合成行情的公开筛选示例"},
        {"key": "volume_demo", "name": "量能演示", "description": "展示策略选择与结果表格"},
    ])


@market_bp.post("/scanner/run_strategy")
def scanner_run():
    payload = request.get_json(silent=True) or {}
    stocks = provider().stock_list()
    rows = [
        {**stock, "code": stock["dm"], "name": stock["mc"], "score": round(92 - index * 7.5, 2), "reason": "synthetic demo signal"}
        for index, stock in enumerate(stocks)
    ]
    return jsonify({"data": rows, "date": payload.get("date", "2026-08-28"), "count": len(rows)})


@market_bp.get("/backtest/strategies")
def backtest_strategies():
    return jsonify(sorted({item["strategy_name"] for item in provider().backtests()}))


@market_bp.get("/backtest/industries")
def backtest_industries():
    return jsonify(sorted({item["industry"] for item in provider().backtests()}))


@market_bp.get("/backtest/leaderboard")
def backtest_leaderboard():
    rows = provider().backtests()
    strategy = request.args.get("strategy_name")
    industry = request.args.get("industry")
    code = request.args.get("stock_code") or request.args.get("search")
    if strategy:
        rows = [row for row in rows if row["strategy_name"] == strategy]
    if industry:
        rows = [row for row in rows if row["industry"] == industry]
    if code:
        rows = [row for row in rows if code in row["stock_code"] or code in row.get("note", "")]
    return jsonify(rows)


@market_bp.delete("/backtest/records/<int:record_id>")
def delete_backtest_record(record_id: int):
    return ({"deleted": True}, 200) if provider().delete_backtest(record_id) else ({"error": "record not found"}, 404)


@market_bp.delete("/backtest/strategies")
def delete_backtest_strategy():
    name = request.args.get("name", "")
    ids = [item["id"] for item in provider().backtests() if item["strategy_name"] == name]
    for record_id in ids:
        provider().delete_backtest(record_id)
    return {"deleted": len(ids), "strategy_name": name}


@market_bp.get("/backtest/detail")
def backtest_detail():
    result = provider().backtest_detail(request.args.get("record_id", type=int, default=1))
    return jsonify(result) if result else ({"error": "record not found"}, 404)


@market_bp.get("/backtest/analysis")
def backtest_analysis():
    return jsonify({
        "distribution": {"labels": ["<-5%", "-5~0%", "0~5%", "5~10%", ">10%"], "values": [0, 1, 0, 1, 2]},
        "industry_analysis": [[58.2, 1.42, 12, "金融示例", 1.31], [64.5, 1.76, 9, "科技示例", 1.58], [55.4, 1.18, 7, "制造示例", 1.09]],
        "scale_analysis": [[61.0, 1.53, 10, "大盘示例", 1.43], [57.2, 1.27, 8, "中盘示例", 1.17], [66.1, 1.82, 5, "小盘示例", 1.69]],
    })