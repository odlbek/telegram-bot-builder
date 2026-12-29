from dataclasses import dataclass
import os
from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    builder_bot_token: str
    run_mode: str
    webhook_base_url: str
    webhook_host: str
    webhook_port: int
    webhook_secret: str
    default_gemini_api_key: str
    gemini_model: str
    database_path: str
    turso_database_url: str
    turso_auth_token: str


def get_settings() -> Settings:
    token = os.getenv("BUILDER_BOT_TOKEN", "").strip()
    if not token or token == "1234567890:YOUR_BUILDER_BOT_TOKEN_HERE":
        raise ValueError(
            "BUILDER_BOT_TOKEN .env faylida yoki Vercel Environment Variables da ko'rsatilmagan!"
        )

    run_mode = os.getenv("RUN_MODE", "webhook" if os.getenv("VERCEL") else "polling").strip().lower()
    if run_mode not in ("polling", "webhook"):
        raise ValueError("RUN_MODE faqat 'polling' yoki 'webhook' bo'lishi mumkin.")

    vercel_url = os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL") or ""
    default_webhook = f"https://{vercel_url}" if vercel_url else ""

    return Settings(
        builder_bot_token=token,
        run_mode=run_mode,
        webhook_base_url=(os.getenv("WEBHOOK_BASE_URL", "").strip() or default_webhook).rstrip("/"),
        webhook_host=os.getenv("WEBHOOK_HOST", "0.0.0.0"),
        webhook_port=int(os.getenv("WEBHOOK_PORT", "8080")),
        webhook_secret=os.getenv("WEBHOOK_SECRET", "change_this_secret_token"),
        default_gemini_api_key=os.getenv("DEFAULT_GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip(),
        database_path=os.getenv("DATABASE_PATH", "data/bot_builder.db").strip(),
        turso_database_url=os.getenv("TURSO_DATABASE_URL", "").strip(),
        turso_auth_token=os.getenv("TURSO_AUTH_TOKEN", "").strip(),
    )
