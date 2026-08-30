from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS

from .providers import DemoProvider
from .routes import market_bp, news_bp, portfolio_bp


def create_app(testing: bool = False) -> Flask:
    project_root = Path(__file__).resolve().parents[1]
    frontend_dist = project_root / "frontend" / "dist"
    app = Flask(__name__, static_folder=str(frontend_dist), static_url_path="")
    app.config.update(TESTING=testing, JSON_AS_ASCII=False)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    app.extensions["demo_provider"] = DemoProvider()
    app.register_blueprint(news_bp, url_prefix="/api")
    app.register_blueprint(market_bp, url_prefix="/api")
    app.register_blueprint(portfolio_bp, url_prefix="/api")

    @app.get("/")
    def index():
        if frontend_dist.joinpath("index.html").exists():
            return send_from_directory(frontend_dist, "index.html")
        return jsonify({
            "name": "News Quant Public",
            "mode": "public-demo",
            "message": "Frontend is served by Vite in development. See README.md.",
            "health": "/api/health",
        })

    @app.get("/<path:path>")
    def frontend_files(path: str):
        candidate = frontend_dist / path
        if candidate.is_file():
            return send_from_directory(frontend_dist, path)
        if frontend_dist.joinpath("index.html").exists():
            return send_from_directory(frontend_dist, "index.html")
        return {"error": "frontend build not found"}, 404

    return app


if __name__ == "__main__":
    create_app().run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")), debug=os.getenv("FLASK_DEBUG") == "1")