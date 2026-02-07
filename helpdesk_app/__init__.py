from __future__ import annotations

import os

from flask import Flask

from helpdesk_app.config import Settings
from helpdesk_app.extensions import db, migrate


def create_app() -> Flask:
    """
    Flask application factory.

    Configuration is sourced from environment variables (no hardcoded secrets).
    """
    app = Flask(__name__, instance_relative_config=False)

    # Load local .env for developer convenience (file is gitignored).
    try:
        from dotenv import load_dotenv  # type: ignore

        load_dotenv()
    except Exception:
        pass

    settings = Settings.from_env()
    app.config.from_mapping(
        SECRET_KEY=settings.flask_secret_key,
        HELPDESK_API_KEY=settings.api_key,
        SQLALCHEMY_DATABASE_URI=settings.database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )

    # Extensions
    db.init_app(app)
    migrate.init_app(app, db)

    # Ensure models are registered for migrations
    from helpdesk_app import models as _models  # noqa: F401

    # Blueprints
    from helpdesk_app.api.routes import api_bp
    from helpdesk_app.web.routes import web_bp

    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")

    # CLI commands
    from helpdesk_app.cli import register_cli

    register_cli(app)

    # Health check
    @app.get("/health")
    def health():
        return {"status": "ok"}

    # Helpful startup info (kept minimal; no secrets)
    app.logger.info("Helpdesk app starting (env=%s)", os.getenv("FLASK_ENV", "production"))

    return app

