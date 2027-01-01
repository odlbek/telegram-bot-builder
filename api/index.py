import hashlib
import hmac
import json
from urllib.parse import parse_qsl

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand, MenuButtonCommands, Update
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
  <button class="btn" onclick="Telegram.WebApp.close()">Botga qaytish</button>
  <script>
    if (window.Telegram && Telegram.WebApp) {
      Telegram.WebApp.ready();
      Telegram.WebApp.expand();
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


@app.get("/music-app", response_class=HTMLResponse)
async def music_app_page(bot_id: int = 0) -> str:
    return """<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Music Mini App</title>
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; }
    body { background: radial-gradient(circle at top, #2e1065 0%, #0f0a1f 55%, #090612 100%); color: #fff; min-height: 100vh; padding: 16px 16px 120px; }
    .topbar { display: flex; align-items: center; justify-content: space-between; margin-bottom: 16px; }
    .greet { font-size: 18px; font-weight: 700; }
    .badge { font-size: 11px; color: #c4b5fd; border: 1px solid rgba(196,181,253,0.35); padding: 3px 8px; border-radius: 999px; margin-left: 8px; }
    .chips { display: flex; gap: 8px; overflow-x: auto; padding-bottom: 10px; scrollbar-width: none; }
    .chip { background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.08); color: #e2e8f0; padding: 8px 14px; border-radius: 999px; font-size: 13px; white-space: nowrap; }
    .chip.active { background: #7c3aed; border-color: #7c3aed; color: #fff; }
    .hero { margin-top: 10px; border-radius: 20px; padding: 20px; background: linear-gradient(135deg, #4c1d95 0%, #1e1b4b 100%); border: 1px solid rgba(255,255,255,0.12); position: relative; overflow: hidden; }
    .hero small { color: #fbbf24; font-weight: 700; letter-spacing: 0.6px; }
    .hero h2 { font-size: 26px; margin: 8px 0 6px; line-height: 1.1; }
    .hero p { font-size: 13px; color: #cbd5e1; max-width: 75%; }
    .play-fab { position: absolute; right: 18px; bottom: 18px; width: 48px; height: 48px; border-radius: 50%; border: none; background: #fbbf24; color: #111827; font-size: 20px; cursor: pointer; font-weight: bold; }
    .section-title { font-size: 18px; font-weight: 700; margin: 20px 0 10px; }
    .moods { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    .mood { border-radius: 18px; padding: 16px; min-height: 110px; display: flex; flex-direction: column; justify-content: flex-end; }
    .mood.energy { background: linear-gradient(135deg, #fb7185, #be123c); }
    .mood.happy { background: linear-gradient(135deg, #fbbf24, #d97706); }
    .mood h3 { font-size: 17px; }
    .mood span { font-size: 12px; opacity: 0.85; }
    .track-list { display: flex; flex-direction: column; gap: 10px; }
    .track { background: rgba(255,255,255,0.06); border-radius: 14px; padding: 12px; display: flex; align-items: center; gap: 12px; cursor: pointer; }
    .cover { width: 44px; height: 44px; border-radius: 10px; background: linear-gradient(135deg, #22c55e, #0d9488); display: flex; align-items: center; justify-content: center; font-weight: 800; }
    .t-info { flex: 1; min-width: 0; }
    .t-title { font-size: 14px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .t-artist { font-size: 12px; color: #94a3b8; }
    .player { position: fixed; left: 12px; right: 12px; bottom: 64px; background: rgba(30,27,75,0.95); backdrop-filter: blur(12px); border: 1px solid rgba(255,255,255,0.1); border-radius: 16px; padding: 10px 14px; display: flex; align-items: center; gap: 12px; }
    .nav { position: fixed; left: 0; right: 0; bottom: 0; height: 56px; background: #090612; border-top: 1px solid rgba(255,255,255,0.08); display: grid; grid-template-columns: repeat(4, 1fr); align-items: center; text-align: center; font-size: 11px; color: #94a3b8; }
    .nav .active { color: #fbbf24; font-weight: 600; }
  </style>
</head>
<body>
  <div class="topbar">
    <div><span class="greet">Xayrli kech ✨</span><span class="badge">MUSIC</span></div>
    <div>🎧</div>
  </div>
  <div style="display:flex;gap:8px;margin-bottom:12px;">
    <input id="searchInput" type="text" placeholder="Qo'shiq yoki ijrochi qidiring..." onkeydown="if(event.key==='Enter')searchSongs()" style="flex:1;padding:11px 14px;border-radius:14px;border:1px solid rgba(255,255,255,0.12);background:rgba(255,255,255,0.08);color:#fff;font-size:14px;outline:none;" />
    <button onclick="searchSongs()" style="padding:0 16px;border:none;border-radius:14px;background:#7c3aed;color:#fff;font-weight:700;cursor:pointer;">🔎</button>
  </div>
  <div class="chips">
    <div class="chip active" onclick="pickChip(this,'uzbek hits')">Hammasi</div>
    <div class="chip" onclick="pickChip(this,'uzbek pop')">O'zbekcha</div>
    <div class="chip" onclick="pickChip(this,'russian hits')">Ruscha</div>
    <div class="chip" onclick="pickChip(this,'top global hits')">Xorijiy</div>
    <div class="chip" onclick="pickChip(this,'phonk')">Chart</div>
    <div class="chip" onclick="pickChip(this,'new music 2026')">Yangi</div>
  </div>
  <div class="hero">
    <small>● TINGLA AI</small>
    <h2>Mening<br/>to'lqinim</h2>
    <p>Kayfiyatingizga mos, sizning didingizda tanlangan treklar</p>
    <button class="play-fab" onclick="togglePlay()">▶</button>
  </div>
  <div class="section-title">Kayfiyat bo'yicha</div>
  <div class="moods">
    <div class="mood energy"><h3>Energiya</h3><span>103–136 BPM</span></div>
    <div class="mood happy"><h3>Quvnoq</h3><span>108–129 BPM</span></div>
  </div>
  <div class="section-title">So'nggi qo'shiqlar</div>
  <div id="tracks" class="track-list"><p style="color:#94a3b8;font-size:13px;">Yuklanmoqda...</p></div>

  <div class="player">
    <div class="cover" id="pCover">M</div>
    <div class="t-info">
      <div class="t-title" id="pTitle">Qo'shiq tanlang</div>
      <div class="t-artist" id="pArtist">Botga qaytib yuklang</div>
    </div>
    <button onclick="togglePlay()" id="pBtn" style="background:none;border:none;color:#fff;font-size:20px;cursor:pointer;">▶</button>
  </div>
  <div class="nav">
    <div class="active">🏠<br/>Asosiy</div>
    <div onclick="Telegram.WebApp.close()">🔎<br/>Qidiruv</div>
    <div>📊<br/>Trend</div>
    <div>📚<br/>Kutubxona</div>
  </div>
  <audio id="audioPlayer" preload="none"></audio>
  <script>
    if (window.Telegram && Telegram.WebApp) {
      Telegram.WebApp.ready();
      Telegram.WebApp.expand();
    }
    const audio = document.getElementById('audioPlayer');
    let playing = false;
    function togglePlay() {
      if (!audio.src) return;
      if (playing) { audio.pause(); playing = false; }
      else { audio.play().catch(()=>{}); playing = true; }
      document.getElementById('pBtn').textContent = playing ? '⏸' : '▶';
    }
    audio.addEventListener('ended', () => {
      playing = false;
      document.getElementById('pBtn').textContent = '▶';
    });
    function renderTracks(tracks) {
      const box = document.getElementById('tracks');
      if (!tracks || !tracks.length) {
        box.innerHTML = '<p style="color:#94a3b8;font-size:13px;">Hech narsa topilmadi. Boshqa nom yozib ko\\'ring!</p>';
        return;
      }
      box.innerHTML = tracks.map((t, i) => `
        <div class="track" onclick="playIdx(${i})">
          <div class="cover" style="${t.cover ? 'background:url('+t.cover+') center/cover;' : ''}">${t.cover ? '' : (t.title||'M')[0].toUpperCase()}</div>
          <div class="t-info">
            <div class="t-title">${t.title}</div>
            <div class="t-artist">${t.artist}</div>
          </div>
          <div>▶</div>
        </div>
      `).join('');
      window._currentTracks = tracks;
    }
    function playIdx(i) {
      const t = (window._currentTracks || [])[i];
      if (!t) return;
      document.getElementById('pTitle').textContent = t.title;
      document.getElementById('pArtist').textContent = t.artist;
      const cov = document.getElementById('pCover');
      if (t.cover) { cov.style.background = `url(${t.cover}) center/cover`; cov.textContent = ''; }
      else { cov.style.background = 'linear-gradient(135deg,#22c55e,#0d9488)'; cov.textContent = (t.title||'M')[0].toUpperCase(); }
      if (t.preview) {
        audio.src = t.preview;
        audio.play().catch(()=>{});
        playing = true;
        document.getElementById('pBtn').textContent = '⏸';
      }
    }
    async function searchSongs(customQ) {
      const q = customQ || document.getElementById('searchInput').value.trim() || 'uzbek hits';
      const box = document.getElementById('tracks');
      box.innerHTML = '<p style="color:#94a3b8;font-size:13px;">Yuklanmoqda...</p>';
      try {
        const res = await fetch('/api/music-search?q=' + encodeURIComponent(q));
        const data = await res.json();
        renderTracks(data.tracks || []);
      } catch (e) {
        box.innerHTML = '<p style="color:#94a3b8;font-size:13px;">Yuklashda xatolik.</p>';
      }
    }
    function pickChip(el, q) {
      document.querySelectorAll('.chip').forEach(c => c.classList.remove('active'));
      el.classList.add('active');
      searchSongs(q);
    }
    searchSongs('uzbek hits');
  </script>
</body>
</html>"""


@app.get("/api/music-search")
async def api_music_search(q: str = "uzbek music") -> dict:
    import httpx
    query = (q or "uzbek music").strip()
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://itunes.apple.com/search",
                params={"term": query, "media": "music", "entity": "song", "limit": 20},
            )
            resp.raise_for_status()
            data = resp.json()
        tracks = [
            {
                "id": item.get("trackId"),
                "title": item.get("trackName") or "Nomsiz",
                "artist": item.get("artistName") or "Noma'lum",
                "cover": (item.get("artworkUrl100") or "").replace("100x100", "300x300"),
                "preview": item.get("previewUrl") or "",
            }
            for item in data.get("results", [])
            if item.get("previewUrl")
        ]
        return {"tracks": tracks}
    except Exception:
        return {"tracks": []}


@app.get("/api/tracks")
async def api_tracks(bot_id: int = 0) -> dict:
    _, db, _, _ = _get_runtime()
    await _ensure_init(db)
    if not bot_id:
        return {"tracks": []}
    tracks = await db.list_tracks(bot_id)
    return {
        "tracks": [
            {"id": t["id"], "title": t["title"], "artist": t["artist"]}
            for t in tracks
        ]
    }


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
                BotCommand(command="ref", description="Referal havola / Referral"),
                BotCommand(command="lang", description="Til / Language / Язык"),
                BotCommand(command="admin", description="Admin panel"),
                BotCommand(command="help", description="Yordam / Help / Помощь"),
            ]
        )
        await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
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
