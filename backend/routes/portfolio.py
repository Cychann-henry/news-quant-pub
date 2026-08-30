from flask import Blueprint, current_app, jsonify, request

portfolio_bp = Blueprint("portfolio", __name__)


def provider():
    return current_app.extensions["demo_provider"]


@portfolio_bp.route("/stock_pools", methods=["GET", "POST"])
def pools():
    if request.method == "GET":
        return jsonify(provider().pools())
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    if not name:
        return {"error": "name is required"}, 400
    return jsonify(provider().create_pool(name, str(payload.get("description", "")))), 201


@portfolio_bp.route("/stock_pools/<int:pool_id>", methods=["PUT", "DELETE"])
def pool_item(pool_id: int):
    if request.method == "DELETE":
        return ({"deleted": True}, 200) if provider().delete_pool(pool_id) else ({"error": "pool not found"}, 404)
    result = provider().update_pool(pool_id, request.get_json(silent=True) or {})
    return (jsonify(result), 200) if result else ({"error": "pool not found"}, 404)


@portfolio_bp.get("/stock_pools/<int:pool_id>/stocks")
def pool_stocks(pool_id: int):
    return jsonify(provider().pool_stocks(pool_id))


@portfolio_bp.route("/stock_pools/entries", methods=["POST", "DELETE"])
def pool_entries():
    payload = request.get_json(silent=True) or {}
    stock_code = str(payload.get("stock_code", ""))
    if request.method == "POST":
        pool_ids = payload.get("pool_ids") or ([payload["pool_id"]] if "pool_id" in payload else [])
        provider().add_to_pools(stock_code, [int(item) for item in pool_ids])
        return {"updated": True}
    provider().remove_from_pool(int(payload.get("pool_id", 0)), stock_code)
    return {"updated": True}