from flask import Blueprint, current_app, jsonify, request

news_bp = Blueprint("news", __name__)


def provider():
    return current_app.extensions["demo_provider"]


@news_bp.get("/events")
def events():
    return jsonify(provider().events())


@news_bp.route("/event", methods=["GET", "POST", "PUT"])
def event_collection():
    if request.method == "GET":
        names = request.args.getlist("names[]")
        rows = provider().news()
        return jsonify([item for item in rows if not names or any(name in item["tags"] for name in names)])
    payload = request.get_json(silent=True) or {}
    name = str(payload.get("name", "")).strip()
    if not name:
        return {"error": "name is required"}, 400
    if request.method == "POST":
        return jsonify(provider().create_event(name)), 201
    result = provider().update_event(name, str(payload.get("summary_md", "")))
    return (jsonify(result), 200) if result else ({"error": "event not found"}, 404)


@news_bp.route("/event/<path:name>", methods=["GET", "DELETE"])
def event_item(name: str):
    if request.method == "DELETE":
        return ({"deleted": True}, 200) if provider().delete_event(name) else ({"error": "event not found"}, 404)
    event = next((item for item in provider().events() if item["name"] == name), None)
    return (jsonify(event), 200) if event else ({"error": "event not found"}, 404)


@news_bp.post("/event/news")
def add_event_news():
    payload = request.get_json(silent=True) or {}
    ok = provider().tag_news(str(payload.get("name", "")), str(payload.get("url", "")))
    return ({"updated": True}, 200) if ok else ({"error": "news not found"}, 404)


@news_bp.delete("/event/news")
def remove_event_news():
    payload = request.get_json(silent=True) or {}
    ok = provider().untag_news(str(payload.get("name", "")), str(payload.get("url", "")))
    return ({"updated": True}, 200) if ok else ({"error": "news not found"}, 404)


@news_bp.get("/news_tags")
def news_tags():
    return jsonify([{"date": item["date"], "tags": item["tags"]} for item in provider().news()])


@news_bp.get("/news/list")
def news_list():
    rows = provider().news(request.args.get("date"), request.args.get("url"))
    if request.args.get("url"):
        return jsonify(rows[0] if rows else {})
    return jsonify(rows)


@news_bp.post("/news/comment")
def news_comment():
    payload = request.get_json(silent=True) or {}
    result = provider().set_news_comment(str(payload.get("url", "")), str(payload.get("comment", "")))
    return (jsonify(result), 200) if result else ({"error": "news not found"}, 404)


@news_bp.post("/ai_news/analyze")
def analyze_news():
    payload = request.get_json(silent=True) or {}
    url = str(payload.get("url", ""))
    rows = provider().news(url=url)
    summary = rows[0]["ai_summary"] if rows else "公开演示分析：该接口只返回本地合成内容。"
    return {"ai_summary": summary, "summary": summary, "provider": "local-demo"}