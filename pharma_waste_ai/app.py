"""Main Flask application factory and entry point for Pharma Waste AI."""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request
from config import Config
from database.db import get_connection, init_app_db
from database.schema import create_tables
from database.seed import seed_database
from routes.admin import admin_bp
from routes.auth import auth_bp
from routes.main import main_bp
from routes.modules import modules_bp
from utils.auth import current_user


def create_app(test_config: dict | None = None) -> Flask:
    """Create, configure, and initialize the Pharma Waste AI Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    init_app_db(app)

    with app.app_context():
        conn = get_connection(app.config["DATABASE"])
        try:
            create_tables(conn)
            seed_database(conn)
        finally:
            conn.close()

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(modules_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        return {
            "active_user": current_user(),
            "app_name": app.config["APP_NAME"],
            "app_subtitle": app.config["APP_SUBTITLE"],
            "demo_disclaimer": app.config["DEMO_DISCLAIMER"],
        }

    @app.errorhandler(403)
    def forbidden(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Access denied: administrator role required."}), 403
        return render_template("error.html", code=403, title="Access Restricted", message="Administrator privileges are required to view this resource."), 403

    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Requested resource not found."}), 404
        return render_template("error.html", code=404, title="Page Not Found", message="The requested endpoint or page does not exist."), 404

    @app.errorhandler(500)
    def server_error(error):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Internal server error."}), 500
        return render_template("error.html", code=500, title="Server Error", message="An unexpected error occurred while processing your request."), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
