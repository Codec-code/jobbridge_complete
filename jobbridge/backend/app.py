"""
app.py – JobBridge Flask application factory and entry point.

Run in development:
    python app.py

Run with Gunicorn (production):
    gunicorn -w 4 -b 0.0.0.0:5000 "app:create_app('production')"
"""
import os
from flask import Flask, jsonify
from config import config_map
from extensions import db, jwt, migrate, cors


def create_app(env: str = None) -> Flask:
    env = env or os.environ.get("FLASK_ENV", "development")
    cfg = config_map.get(env, config_map["default"])

    app = Flask(__name__)
    app.config.from_object(cfg)

    # ── Initialise extensions ──────────────────────────────────────────────
    db.init_app(app)
    jwt.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(app,
                  resources={r"/api/*": {"origins": cfg.CORS_ORIGINS}},
                  supports_credentials=True)

    # ── Register blueprints under /api prefix ──────────────────────────────
    from routes.auth          import auth_bp
    from routes.profiles      import profiles_bp
    from routes.jobs          import jobs_bp
    from routes.applications  import applications_bp
    from routes.verification  import verification_bp
    from routes.admin         import admin_bp
    from routes.notifications import notifications_bp

    api_prefix = "/api/v1"
    app.register_blueprint(auth_bp,          url_prefix=f"{api_prefix}/auth")
    app.register_blueprint(profiles_bp,      url_prefix=f"{api_prefix}/profiles")
    app.register_blueprint(jobs_bp,          url_prefix=f"{api_prefix}/jobs")
    app.register_blueprint(applications_bp,  url_prefix=f"{api_prefix}/applications")
    app.register_blueprint(verification_bp,  url_prefix=f"{api_prefix}/verification")
    app.register_blueprint(admin_bp,         url_prefix=f"{api_prefix}/admin")
    app.register_blueprint(notifications_bp, url_prefix=f"{api_prefix}/notifications")

    # ── Global error handlers ──────────────────────────────────────────────
    @app.errorhandler(404)
    def handle_404(e):
        return jsonify({"success": False, "message": "Endpoint not found."}), 404

    @app.errorhandler(405)
    def handle_405(e):
        return jsonify({"success": False, "message": "Method not allowed."}), 405

    @app.errorhandler(500)
    def handle_500(e):
        return jsonify({"success": False, "message": "Internal server error."}), 500

    # ── JWT error handlers ─────────────────────────────────────────────────
    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify({"success": False, "message": f"Missing token: {reason}"}), 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return jsonify({"success": False, "message": f"Invalid token: {reason}"}), 422

    @jwt.expired_token_loader
    def expired_token(header, payload):
        return jsonify({"success": False, "message": "Token has expired."}), 401

    # ── Health check ───────────────────────────────────────────────────────
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "JobBridge API v1"})

    return app


# ── Dev entry-point ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    application = create_app("development")
    with application.app_context():
        db.create_all()          # Auto-create tables in dev if needed
    application.run(host="0.0.0.0", port=5000, debug=True)
