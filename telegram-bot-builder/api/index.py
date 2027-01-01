import hashlib
import hmac
import json
from urllib.parse import parse_qsl

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, MenuButtonWebApp, Update, WebAppInfo
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.builder_bot import build_builder_dispatcher
from app.config import get_settings
from app.db import Database
from app.manager import BotManager


def _verify_webapp_user_id(init_data: str, bot_token: str) -> int:
    """Telegram Mini App initData imzosini tekshirib, haqiqiy user_id ni qaytaradi."""
    if not init_data:
        return 0
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop("hash", "")
        if not received_hash:
            return 0
        data_check_string = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret_key = hmac.new(b"WebAppData", bot_token.encode(), hashlib.sha256).digest()
        computed_hash = hmac.new(secret_key, data_check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(computed_hash, received_hash):
            return 0
        user_obj = json.loads(pairs.get("user", "{}"))
        return int(user_obj.get("id") or 0)
    except Exception:
        return 0

app = FastAPI(title="Telegram Bot Builder (Vercel + Turso)")

_initialized = False
_runtime_cache = None
_builder_bot_cache = None


def _get_runtime():
    global _runtime_cache
    if _runtime_cache is None:
        settings = get_settings()
        db = Database(
            db_path=settings.database_path,
            turso_url=settings.turso_database_url,
            turso_auth_token=settings.turso_auth_token,
        )
        manager = BotManager(db, settings)
        builder_dp = build_builder_dispatcher(db, manager)
        _runtime_cache = (settings, db, manager, builder_dp)
    return _runtime_cache


def _get_builder_bot(token: str) -> Bot:
    """Bitta Bot sessionni qayta ishlatib, javoblarni ancha tezlashtiradi."""
    global _builder_bot_cache
    if _builder_bot_cache is None:
        _builder_bot_cache = Bot(
            token=token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
    return _builder_bot_cache


async def _ensure_init(db: Database) -> None:
    global _initialized
    if not _initialized:
        await db.init()
        _initialized = True


@app.get("/")
@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "mode": "vercel-serverless"}


@app.get("/webapp", response_class=HTMLResponse)
async def webapp_page() -> str:
    return """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Soluvine Bot Builder</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root {
      --bg: var(--tg-theme-bg-color, #0f172a);
      --card: var(--tg-theme-secondary-bg-color, #1e293b);
      --text: var(--tg-theme-text-color, #f8fafc);
      --hint: var(--tg-theme-hint-color, #94a3b8);
      --btn: var(--tg-theme-button-color, #3b82f6);
      --btn-text: var(--tg-theme-button-text-color, #ffffff);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    body { background: var(--bg); color: var(--text); padding: 16px; }
    .header { text-align: center; margin-bottom: 20px; }
    .header h1 { font-size: 22px; margin-bottom: 6px; }
    .header p { font-size: 14px; color: var(--hint); }
    .grid { display: grid; grid-template-columns: 1fr; gap: 12px; }
    .card {
      background: var(--card); border-radius: 14px; padding: 14px 16px;
      display: flex; align-items: center; gap: 12px;
      border: 1px solid rgba(255,255,255,0.06);
    }
    .icon { font-size: 28px; }
    .info h3 { font-size: 16px; margin-bottom: 4px; }
    .info p { font-size: 13px; color: var(--hint); line-height: 1.4; }
    .btn {
      margin-top: 20px; width: 100%; padding: 14px; border: none; border-radius: 12px;
      background: var(--btn); color: var(--btn-text); font-size: 15px; font-weight: 600; cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="header">
    <h1>🚀 Soluvine Bot Builder</h1>
    <p>Kod yozmasdan 1 daqiqada Telegram bot yarating</p>
  </div>
  <div class="grid">
    <div class="card">
      <div class="icon">🛍</div>
      <div class="info">
        <h3>Savdo bot</h3>
        <p>Katalog, savatcha, buyurtmalarni adminga yuborish va /admin panel.</p>
      </div>
    </div>
    <div class="card">
      <div class="icon">🎬</div>
      <div class="info">
        <h3>Kino bot</h3>
        <p>Kod orqali tezkor kino qidiruv va /admin orqali video yuklash.</p>
      </div>
    </div>
    <div class="card">
      <div class="icon">🎵</div>
      <div class="info">
        <h3>Musiqa bot</h3>
        <p>Qo'shiq va ijrochi bo'yicha qidiruv, MP3 yuklash.</p>
      </div>
    </div>
    <div class="card">
      <div class="icon">🤖</div>
      <div class="info">
        <h3>AI Yordamchi bot</h3>
        <p>Gemini sun'iy intellekt bilan savol-javob (o'z API kalitingiz bilan).</p>
      </div>
    </div>
  </div>
  <div class="card" style="margin-top:12px; display:block;">
    <h3 style="margin-bottom:8px;">💎 Tariflar va Limit</h3>
    <p style="font-size:13px; color:var(--hint); line-height:1.5;">
      🆓 <b>Bepul:</b> haftasiga 5 ta bot • har 1 ta referal = +1 bepul bot<br/>
      👑 <b>VIP (29,000 so'm/oy):</b> cheksiz bot yaratish<br/>
      📩 Xarid uchun: <b>@BY_PE</b>
    </p>
  </div>
  <div class="card" style="margin-top:12px; display:block;">
    <h3 style="margin-bottom:8px;">🎁 Promokod (1 oylik VIP)</h3>
    <div style="display:flex; gap:8px;">
      <input id="promoInput" type="text" placeholder="Promokodni kiriting..." style="flex:1; padding:10px; border-radius:10px; border:1px solid rgba(255,255,255,0.15); background:rgba(0,0,0,0.2); color:var(--text); font-size:14px;" />
      <button onclick="applyPromo()" style="padding:10px 14px; border:none; border-radius:10px; background:var(--btn); color:var(--btn-text); font-weight:600; cursor:pointer;">Faollashtirish</button>
    </div>
    <p id="promoMsg" style="margin-top:8px; font-size:13px; color:var(--hint);"></p>
  </div>
  <button class="btn" onclick="Telegram.WebApp.close()">Botga qaytish</button>
  <script>
    if (window.Telegram && Telegram.WebApp) {
      Telegram.WebApp.ready();
      Telegram.WebApp.expand();
    }
    async function applyPromo() {
      const code = document.getElementById('promoInput').value.trim();
      const msg = document.getElementById('promoMsg');
      const initData = (window.Telegram && Telegram.WebApp && Telegram.WebApp.initData) ? Telegram.WebApp.initData : '';
      const res = await fetch('/api/promo', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({init_data: initData, code})
      });
      const data = await res.json();
      msg.textContent = data.message;
      msg.style.color = data.ok ? '#4ade80' : '#f87171';
    }
  </script>
</body>
</html>"""


@app.post("/api/promo")
async def api_promo(request: Request) -> dict:
    settings, db, _, _ = _get_runtime()
    await _ensure_init(db)
    body = await request.json()
    code = str(body.get("code", "")).strip().upper()
    init_data = str(body.get("init_data", ""))
    user_id = _verify_webapp_user_id(init_data, settings.builder_bot_token)
    if code not in ("UZBEKISTAN", "ODILBEK"):
        return {"ok": False, "message": "❌ Noto'g'ri promokod."}
    if not user_id:
        return {"ok": True, "message": "✅ Promokod to'g'ri! Botda /promo yozib faollashtiring."}
    ok, info = await db.redeem_promo(user_id, code)
    if not ok and info == "already_used":
        return {"ok": False, "message": "⚠️ Siz bu promokoddan allaqachon foydalangansiz."}
    return {"ok": True, "message": f"🎉 Tabriklaymiz! VIP faollashtirildi! ({info[:10]} gacha)"}


@app.get("/setup-webhook")
async def setup_webhook() -> dict:
    """Asosiy Builder bot webhookini bir marta bosish bilan o'rnatadi."""
    settings, db, _, _ = _get_runtime()
    await _ensure_init(db)
    if not settings.webhook_base_url:
        raise HTTPException(status_code=400, detail="WEBHOOK_BASE_URL topilmadi.")
    builder_url = f"{settings.webhook_base_url}/webhook/builder"
    bot = Bot(
        token=settings.builder_bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    try:
        await bot.set_webhook(
            url=builder_url,
            secret_token=settings.webhook_secret,
            drop_pending_updates=False,
        )
        await bot.set_my_commands(
            [
                BotCommand(command="start", description="Bosh menyu / Main menu"),
                BotCommand(command="new", description="Yangi bot yaratish / New bot"),
                BotCommand(command="mybots", description="Mening botlarim / My bots"),
                BotCommand(command="tariffs", description="Tariflar va narxlar / Pricing"),
                BotCommand(command="promo", description="Promokod kiritish / Promocode"),
                BotCommand(command="ref", description="Referal havola (+1 bot)"),
                BotCommand(command="lang", description="Til / Language / Язык"),
                BotCommand(command="admin", description="Admin panel"),
                BotCommand(command="help", description="Yordam / Help / Помощь"),
            ]
        )
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="🚀 Mini App",
                web_app=WebAppInfo(url=f"{settings.webhook_base_url}/webapp"),
            )
        )
        me = await bot.get_me()
    finally:
        await bot.session.close()
    return {"ok": True, "bot": f"@{me.username}", "webhook_url": builder_url}


@app.post("/webhook/builder")
async def webhook_builder(
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings, db, _, builder_dp = _get_runtime()
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    await _ensure_init(db)
    payload = await request.json()
    update = Update.model_validate(payload)

    bot = _get_builder_bot(settings.builder_bot_token)
    await builder_dp.feed_update(bot, update)
    return {"ok": True}


_user_dps: dict[int, object] = {}
_user_bots: dict[int, Bot] = {}


@app.post("/webhook/bot/{bot_id}")
async def webhook_user_bot(
    bot_id: int,
    request: Request,
    x_telegram_bot_api_secret_token: str | None = Header(default=None),
) -> dict:
    settings, db, manager, _ = _get_runtime()
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        raise HTTPException(status_code=403, detail="Invalid secret token")

    await _ensure_init(db)
    record = await db.get_bot(bot_id)
    if not record or not record.get("is_active"):
        return {"ok": False, "detail": "Bot inactive or not found"}

    payload = await request.json()
    update = Update.model_validate(payload)
    bot = _user_bots.get(bot_id)
    if bot is None or bot.token != record["bot_token"]:
        bot = Bot(
            token=record["bot_token"],
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        _user_bots[bot_id] = bot
    dp = _user_dps.get(bot_id)
    if dp is None:
        dp = manager._build_dispatcher(record)
        _user_dps[bot_id] = dp
    await dp.feed_update(bot, update)
    return {"ok": True}
