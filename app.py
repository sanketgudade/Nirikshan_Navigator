"""Flask application factory and entry point for Nirikshan Navigator."""

import logging
from flask import Flask, request
from flask_cors import CORS
from config import Config
from backend.models.database import init_db
from backend.routes import register_blueprints
from backend.utils.helpers import api_error


def create_app(config_object=Config) -> Flask:
    """Create and configure the Nirikshan Navigator Flask application."""
    app = Flask(
        __name__,
        template_folder="frontend/templates",
        static_folder="frontend/static",
    )
    app.config.from_object(config_object)

    logging.basicConfig(
        level=logging.INFO if not app.debug else logging.DEBUG,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    CORS(app, resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", "*")}})

    # Initialize SQLite schema & default seeds
    init_db(app.config["DATABASE_PATH"])

    # Register page and REST API blueprints
    register_blueprints(app)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    @app.errorhandler(404)
    def handle_not_found(err):
        if request.path.startswith("/api/"):
            return api_error("NOT_FOUND", "The requested API endpoint does not exist.", 404)
        return ("Page not found", 404)

    @app.errorhandler(405)
    def handle_method_not_allowed(err):
        if request.path.startswith("/api/"):
            return api_error("METHOD_NOT_ALLOWED", "HTTP method not allowed on this endpoint.", 405)
        return ("Method not allowed", 405)

    @app.errorhandler(500)
    def handle_server_error(err):
        app.logger.exception("Unhandled server error")
        if request.path.startswith("/api/"):
            return api_error("INTERNAL_ERROR", "An unexpected server error occurred.", 500)
        return ("Internal server error", 500)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=app.config.get("DEBUG", False))
