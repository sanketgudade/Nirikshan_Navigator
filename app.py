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

    raw_origins = (app.config.get("CORS_ORIGINS") or "").strip()
    if raw_origins == "*":
        CORS(app, resources={r"/api/*": {"origins": "*"}})
    elif raw_origins:
        origins_list = [o.strip() for o in raw_origins.split(",") if o.strip()]
        CORS(app, resources={r"/api/*": {"origins": origins_list}})

    # Initialize SQLite schema & default seeds
    init_db(app.config["DATABASE_PATH"])

    # Register page and REST API blueprints
    register_blueprints(app)

    @app.after_request
    def apply_security_headers(response):
        """Attach defense-in-depth HTTP security headers to every response."""
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), payment=()")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; "
            "script-src 'self' https://cdn.jsdelivr.net https://unpkg.com; "
            "style-src 'self' 'unsafe-inline' https://unpkg.com; "
            "img-src 'self' data: https://*.tile.openstreetmap.org https://unpkg.com; "
            "connect-src 'self'; "
            "frame-ancestors 'self';",
        )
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

    @app.errorhandler(413)
    def handle_payload_too_large(err):
        """Return structured JSON when request payload exceeds MAX_CONTENT_LENGTH."""
        if request.path.startswith("/api/"):
            return api_error("PAYLOAD_TOO_LARGE", "Request payload exceeds the 1 MB limit.", 413)
        return ("Payload too large", 413)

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
