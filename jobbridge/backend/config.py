"""
config.py – JobBridge application configuration
All sensitive values come from environment variables (or .env for dev).
"""
import os
from datetime import timedelta
from urllib.parse import quote_plus
from dotenv import load_dotenv

load_dotenv()

class Config:
    # ── Core ──────────────────────────────────────────────────────────────
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-production")
    DEBUG      = False
    TESTING    = False

    # ── Database ──────────────────────────────────────────────────────────
    DB_USER     = os.environ.get("DB_USER",     "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_HOST     = os.environ.get("DB_HOST",     "localhost")
    DB_PORT     = os.environ.get("DB_PORT",     "3306")
    DB_NAME     = os.environ.get("DB_NAME",     "jobbridge")

    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle":  300,
    }

    # ── JWT ───────────────────────────────────────────────────────────────
    JWT_SECRET_KEY               = os.environ.get("JWT_SECRET_KEY", "jwt-secret-change-me")
    JWT_ACCESS_TOKEN_EXPIRES     = timedelta(hours=2)
    JWT_REFRESH_TOKEN_EXPIRES    = timedelta(days=30)
    JWT_TOKEN_LOCATION           = ["headers"]
    JWT_HEADER_NAME              = "Authorization"
    JWT_HEADER_TYPE              = "Bearer"

    # ── CORS ──────────────────────────────────────────────────────────────
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:5500,http://127.0.0.1:5500").split(",")

    # ── Pagination ────────────────────────────────────────────────────────
    DEFAULT_PAGE_SIZE = 20
    MAX_PAGE_SIZE     = 100


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False

    @classmethod
    def validate(cls):
        """Raise if critical production secrets are still placeholders."""
        required = ["SECRET_KEY", "JWT_SECRET_KEY", "DB_PASSWORD"]
        for key in required:
            val = os.environ.get(key, "")
            if not val or "change-me" in val:
                raise RuntimeError(f"Production secret '{key}' is not properly set.")


config_map = {
    "development": DevelopmentConfig,
    "production":  ProductionConfig,
    "default":     DevelopmentConfig,
}
