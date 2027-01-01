from pathlib import Path
from typing import Any, Optional
import aiosqlite
import httpx


SCHEMA_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS bots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_id INTEGER NOT NULL,
        bot_token TEXT NOT NULL UNIQUE,
        bot_username TEXT NOT NULL,
        bot_type TEXT NOT NULL,
        title TEXT NOT NULL,
        ai_api_key TEXT,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS shop_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bot_id INTEGER NOT NULL,
        name TEXT NOT NULL,
        price INTEGER NOT NULL,
        description TEXT DEFAULT '',
        photo_file_id TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (bot_id) REFERENCES bots(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS shop_cart (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bot_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        qty INTEGER NOT NULL DEFAULT 1,
        UNIQUE(bot_id, user_id, product_id),
        FOREIGN KEY (bot_id) REFERENCES bots(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES shop_products(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS movies (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bot_id INTEGER NOT NULL,
        code TEXT NOT NULL,
        title TEXT NOT NULL,
        description TEXT DEFAULT '',
        video_file_id TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(bot_id, code),
        FOREIGN KEY (bot_id) REFERENCES bots(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS tracks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        bot_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        artist TEXT DEFAULT 'Noma''lum',
        audio_file_id TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (bot_id) REFERENCES bots(id) ON DELETE CASCADE
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS user_prefs (
        user_id INTEGER PRIMARY KEY,
        lang TEXT NOT NULL DEFAULT 'uz'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY,
        tariff TEXT NOT NULL DEFAULT 'free',
        vip_until TEXT,
        bonus_bots INTEGER NOT NULL DEFAULT 0,
        referred_by INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS promo_uses (
        user_id INTEGER NOT NULL,
        code TEXT NOT NULL,
        used_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (user_id, code)
    )
    """,
]


def _to_turso_arg(value: Any) -> dict[str, Any]:
    if value is None:
        return {"type": "null"}
    if isinstance(value, bool):
        return {"type": "integer", "value": "1" if value else "0"}
    if isinstance(value, int):
        return {"type": "integer", "value": str(value)}
    if isinstance(value, float):
        return {"type": "float", "value": value}
    return {"type": "text", "value": str(value)}


def _from_turso_cell(cell: dict[str, Any]) -> Any:
    cell_type = cell.get("type")
    if cell_type == "null":
        return None
    if cell_type == "integer":
        return int(cell["value"])
    if cell_type == "float":
        return float(cell["value"])
    return cell.get("value")


class Database:
    def __init__(
        self,
        db_path: str = "data/bot_builder.db",
        turso_url: str = "",
        turso_auth_token: str = "",
    ) -> None:
        self.db_path = db_path
        self.turso_url = self._normalize_turso_url(turso_url)
        self.turso_auth_token = turso_auth_token.strip()
        self.use_turso = bool(self.turso_url and self.turso_auth_token)

    @staticmethod
    def _normalize_turso_url(url: str) -> str:
        url = url.strip().rstrip("/")
        if url.startswith("libsql://"):
            url = "https://" + url[len("libsql://") :]
        return url

    async def _turso_execute(
        self, sql: str, params: tuple[Any, ...] = ()
    ) -> tuple[list[dict[str, Any]], int, int]:
        payload = {
            "requests": [
                {
                    "type": "execute",
                    "stmt": {
                        "sql": sql,
                        "args": [_to_turso_arg(p) for p in params],
                    },
                },
                {"type": "close"},
            ]
        }
        headers = {
            "Authorization": f"Bearer {self.turso_auth_token}",
            "Content-Type": "application/json",
        }
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(
                f"{self.turso_url}/v2/pipeline", json=payload, headers=headers
            )
            resp.raise_for_status()
            data = resp.json()

        result_wrapper = data["results"][0]
        if result_wrapper.get("type") == "error":
            raise RuntimeError(result_wrapper.get("error", {}).get("message", "Turso error"))

        result = result_wrapper["response"]["result"]
        cols = [c["name"] for c in result.get("cols", [])]
        rows = [
            {cols[i]: _from_turso_cell(cell) for i, cell in enumerate(row)}
            for row in result.get("rows", [])
        ]
        affected = int(result.get("affected_row_count") or 0)
        last_id = int(result.get("last_insert_rowid") or 0)
        return rows, affected, last_id

    async def _execute_all(
        self, sql: str, params: tuple[Any, ...] = ()
    ) -> list[dict[str, Any]]:
        if self.use_turso:
            rows, _, _ = await self._turso_execute(sql, params)
            return rows
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            rows = await (await db.execute(sql, params)).fetchall()
            return [dict(r) for r in rows]

    async def _execute_one(
        self, sql: str, params: tuple[Any, ...] = ()
    ) -> Optional[dict[str, Any]]:
        rows = await self._execute_all(sql, params)
        return rows[0] if rows else None

    async def _execute_write(
        self, sql: str, params: tuple[Any, ...] = ()
    ) -> tuple[int, int]:
        if self.use_turso:
            _, affected, last_id = await self._turso_execute(sql, params)
            return affected, last_id
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(sql, params)
            await db.commit()
            return cursor.rowcount, cursor.lastrowid

    async def init(self) -> None:
        if self.use_turso:
            for stmt in SCHEMA_STATEMENTS:
                await self._turso_execute(stmt)
            return

        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        async with aiosqlite.connect(self.db_path) as db:
            for stmt in SCHEMA_STATEMENTS:
                await db.execute(stmt)
            await db.commit()

    # ---------- BOTS CRUD ----------
    async def create_bot(
        self,
        owner_id: int,
        bot_token: str,
        bot_username: str,
        bot_type: str,
        title: str,
        ai_api_key: Optional[str] = None,
    ) -> dict[str, Any]:
        _, last_id = await self._execute_write(
            """
            INSERT INTO bots (owner_id, bot_token, bot_username, bot_type, title, ai_api_key)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (owner_id, bot_token, bot_username, bot_type, title, ai_api_key),
        )
        row = await self.get_bot(last_id)
        return row or {}

    async def get_bot(self, bot_id: int) -> Optional[dict[str, Any]]:
        return await self._execute_one("SELECT * FROM bots WHERE id = ?", (bot_id,))

    async def get_bot_by_token(self, bot_token: str) -> Optional[dict[str, Any]]:
        return await self._execute_one(
            "SELECT * FROM bots WHERE bot_token = ?", (bot_token,)
        )

    async def list_bots_by_owner(self, owner_id: int) -> list[dict[str, Any]]:
        return await self._execute_all(
            "SELECT * FROM bots WHERE owner_id = ? ORDER BY id DESC", (owner_id,)
        )

    async def list_active_bots(self) -> list[dict[str, Any]]:
        return await self._execute_all(
            "SELECT * FROM bots WHERE is_active = 1 ORDER BY id ASC"
        )

    async def set_bot_active(self, bot_id: int, is_active: bool) -> None:
        await self._execute_write(
            "UPDATE bots SET is_active = ? WHERE id = ?",
            (1 if is_active else 0, bot_id),
        )

    async def update_bot_ai_key(self, bot_id: int, ai_api_key: Optional[str]) -> None:
        await self._execute_write(
            "UPDATE bots SET ai_api_key = ? WHERE id = ?", (ai_api_key, bot_id)
        )

    async def delete_bot(self, bot_id: int, owner_id: int) -> bool:
        affected, _ = await self._execute_write(
            "DELETE FROM bots WHERE id = ? AND owner_id = ?", (bot_id, owner_id)
        )
        return affected > 0

    # ---------- SHOP CRUD ----------
    async def add_product(
        self,
        bot_id: int,
        name: str,
        price: int,
        description: str = "",
        photo_file_id: Optional[str] = None,
    ) -> int:
        _, last_id = await self._execute_write(
            """
            INSERT INTO shop_products (bot_id, name, price, description, photo_file_id)
            VALUES (?, ?, ?, ?, ?)
            """,
            (bot_id, name, price, description, photo_file_id),
        )
        return last_id

    async def list_products(self, bot_id: int) -> list[dict[str, Any]]:
        return await self._execute_all(
            "SELECT * FROM shop_products WHERE bot_id = ? ORDER BY id DESC",
            (bot_id,),
        )

    async def delete_product(self, bot_id: int, product_id: int) -> bool:
        affected, _ = await self._execute_write(
            "DELETE FROM shop_products WHERE id = ? AND bot_id = ?",
            (product_id, bot_id),
        )
        return affected > 0

    async def add_to_cart(self, bot_id: int, user_id: int, product_id: int) -> None:
        await self._execute_write(
            """
            INSERT INTO shop_cart (bot_id, user_id, product_id, qty)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(bot_id, user_id, product_id) DO UPDATE SET qty = qty + 1
            """,
            (bot_id, user_id, product_id),
        )

    async def get_cart(self, bot_id: int, user_id: int) -> list[dict[str, Any]]:
        return await self._execute_all(
            """
            SELECT c.product_id, c.qty, p.name, p.price
            FROM shop_cart c
            JOIN shop_products p ON p.id = c.product_id
            WHERE c.bot_id = ? AND c.user_id = ?
            """,
            (bot_id, user_id),
        )

    async def clear_cart(self, bot_id: int, user_id: int) -> None:
        await self._execute_write(
            "DELETE FROM shop_cart WHERE bot_id = ? AND user_id = ?",
            (bot_id, user_id),
        )

    # ---------- MOVIE CRUD ----------
    async def add_movie(
        self, bot_id: int, code: str, title: str, description: str, video_file_id: str
    ) -> None:
        await self._execute_write(
            """
            INSERT INTO movies (bot_id, code, title, description, video_file_id)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(bot_id, code) DO UPDATE SET
                title = excluded.title,
                description = excluded.description,
                video_file_id = excluded.video_file_id
            """,
            (bot_id, code.strip(), title.strip(), description.strip(), video_file_id),
        )

    async def get_movie_by_code(self, bot_id: int, code: str) -> Optional[dict[str, Any]]:
        return await self._execute_one(
            "SELECT * FROM movies WHERE bot_id = ? AND code = ?",
            (bot_id, code.strip()),
        )

    async def list_movies(self, bot_id: int) -> list[dict[str, Any]]:
        return await self._execute_all(
            "SELECT * FROM movies WHERE bot_id = ? ORDER BY id DESC LIMIT 30",
            (bot_id,),
        )

    async def search_movies(self, bot_id: int, query: str) -> list[dict[str, Any]]:
        like_q = f"%{query.strip()}%"
        return await self._execute_all(
            """
            SELECT * FROM movies
            WHERE bot_id = ? AND (code = ? OR title LIKE ? OR description LIKE ?)
            ORDER BY id DESC LIMIT 15
            """,
            (bot_id, query.strip(), like_q, like_q),
        )

    # ---------- MUSIC CRUD ----------
    async def add_track(
        self, bot_id: int, title: str, artist: str, audio_file_id: str
    ) -> int:
        _, last_id = await self._execute_write(
            """
            INSERT INTO tracks (bot_id, title, artist, audio_file_id)
            VALUES (?, ?, ?, ?)
            """,
            (bot_id, title.strip(), artist.strip() or "Noma'lum", audio_file_id),
        )
        return last_id

    async def search_tracks(self, bot_id: int, query: str) -> list[dict[str, Any]]:
        like_q = f"%{query.strip()}%"
        return await self._execute_all(
            """
            SELECT * FROM tracks
            WHERE bot_id = ? AND (title LIKE ? OR artist LIKE ?)
            ORDER BY id DESC LIMIT 20
            """,
            (bot_id, like_q, like_q),
        )

    async def list_tracks(self, bot_id: int) -> list[dict[str, Any]]:
        return await self._execute_all(
            "SELECT * FROM tracks WHERE bot_id = ? ORDER BY id DESC LIMIT 20",
            (bot_id,),
        )

    async def get_track(self, bot_id: int, track_id: int) -> Optional[dict[str, Any]]:
        return await self._execute_one(
            "SELECT * FROM tracks WHERE bot_id = ? AND id = ?",
            (bot_id, track_id),
        )

    # ---------- USER PREFS (LANGUAGE) ----------
    async def get_user_lang(self, user_id: int) -> str:
        row = await self._execute_one(
            "SELECT lang FROM user_prefs WHERE user_id = ?", (user_id,)
        )
        if row and row.get("lang") in ("uz", "en", "ru"):
            return row["lang"]
        return "uz"

    async def set_user_lang(self, user_id: int, lang: str) -> None:
        if lang not in ("uz", "en", "ru"):
            lang = "uz"
        await self._execute_write(
            """
            INSERT INTO user_prefs (user_id, lang) VALUES (?, ?)
            ON CONFLICT(user_id) DO UPDATE SET lang = excluded.lang
            """,
            (user_id, lang),
        )

    # ---------- USERS, LIMITS, VIP & REFERRALS ----------
    async def ensure_user(self, user_id: int, referred_by: Optional[int] = None) -> tuple[bool, Optional[int]]:
        existing = await self._execute_one(
            "SELECT user_id FROM users WHERE user_id = ?", (user_id,)
        )
        if existing:
            return False, None
        ref = referred_by if (referred_by and referred_by != user_id) else None
        await self._execute_write(
            "INSERT INTO users (user_id, tariff, bonus_bots, referred_by) VALUES (?, 'free', 0, ?)",
            (user_id, ref),
        )
        rewarded_ref: Optional[int] = None
        if ref:
            await self._execute_write(
                "INSERT OR IGNORE INTO users (user_id, tariff, bonus_bots) VALUES (?, 'free', 0)",
                (ref,),
            )
            await self._execute_write(
                "UPDATE users SET bonus_bots = bonus_bots + 1 WHERE user_id = ?",
                (ref,),
            )
            ref_count = await self.count_referrals(ref)
            if ref_count == 5:
                await self.activate_vip(ref, days=30)
            rewarded_ref = ref
        return True, rewarded_ref

    async def count_referrals(self, user_id: int) -> int:
        row = await self._execute_one(
            "SELECT COUNT(*) AS cnt FROM users WHERE referred_by = ?",
            (user_id,),
        )
        return int(row["cnt"]) if row else 0

    async def redeem_promo(self, user_id: int, code: str, days: int = 30) -> tuple[bool, str]:
        promo_days = {
            "UZBEKISTAN": 30,
            "ODILBEK": 365,
        }
        normalized = code.strip().upper()
        if normalized not in promo_days:
            return False, "invalid"
        grant_days = promo_days[normalized]
        await self.ensure_user(user_id)
        already = await self._execute_one(
            "SELECT code FROM promo_uses WHERE user_id = ? AND code = ?",
            (user_id, normalized),
        )
        if already:
            return False, "already_used"
        await self._execute_write(
            "INSERT INTO promo_uses (user_id, code) VALUES (?, ?)",
            (user_id, normalized),
        )
        until = await self.activate_vip(user_id, days=grant_days)
        return True, until

    async def get_user(self, user_id: int) -> dict[str, Any]:
        await self.ensure_user(user_id)
        row = await self._execute_one("SELECT * FROM users WHERE user_id = ?", (user_id,))
        return row or {"user_id": user_id, "tariff": "free", "vip_until": None, "bonus_bots": 0}

    async def is_vip(self, user_id: int) -> bool:
        from datetime import datetime, timezone
        user = await self.get_user(user_id)
        if user.get("tariff") != "vip":
            return False
        vip_until = user.get("vip_until")
        if not vip_until:
            return True
        try:
            dt = datetime.fromisoformat(vip_until)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt > datetime.now(timezone.utc)
        except Exception:
            return False

    async def activate_vip(self, user_id: int, days: int = 30) -> str:
        from datetime import datetime, timedelta, timezone
        await self.ensure_user(user_id)
        until = (datetime.now(timezone.utc) + timedelta(days=days)).isoformat()
        await self._execute_write(
            "UPDATE users SET tariff = 'vip', vip_until = ? WHERE user_id = ?",
            (until, user_id),
        )
        return until

    async def set_user_tariff(self, user_id: int, tariff: str) -> None:
        if tariff == "vip":
            await self.activate_vip(user_id, days=30)
        else:
            await self.ensure_user(user_id)
            await self._execute_write(
                "UPDATE users SET tariff = 'free', vip_until = NULL WHERE user_id = ?",
                (user_id,),
            )

    async def count_weekly_bots(self, user_id: int) -> int:
        row = await self._execute_one(
            "SELECT COUNT(*) AS cnt FROM bots WHERE owner_id = ? AND created_at >= datetime('now', '-7 days')",
            (user_id,),
        )
        return int(row["cnt"]) if row else 0

    async def can_create_bot(self, user_id: int) -> tuple[bool, int, int, bool]:
        used = await self.count_weekly_bots(user_id)
        return True, used, 999, True

    async def list_users(self, limit: int = 25) -> list[dict[str, Any]]:
        return await self._execute_all(
            "SELECT * FROM users ORDER BY created_at DESC LIMIT ?", (limit,)
        )

    async def get_stats(self) -> dict[str, int]:
        u = await self._execute_one("SELECT COUNT(*) AS cnt FROM users")
        u_today = await self._execute_one(
            "SELECT COUNT(*) AS cnt FROM users WHERE date(created_at) = date('now')"
        )
        v = await self._execute_one("SELECT COUNT(*) AS cnt FROM users WHERE tariff = 'vip'")
        b = await self._execute_one("SELECT COUNT(*) AS cnt FROM bots")
        b_shop = await self._execute_one("SELECT COUNT(*) AS cnt FROM bots WHERE bot_type = 'shop'")
        b_movie = await self._execute_one("SELECT COUNT(*) AS cnt FROM bots WHERE bot_type = 'movie'")
        b_music = await self._execute_one("SELECT COUNT(*) AS cnt FROM bots WHERE bot_type = 'music'")
        b_ai = await self._execute_one("SELECT COUNT(*) AS cnt FROM bots WHERE bot_type = 'ai'")
        b_fb = await self._execute_one("SELECT COUNT(*) AS cnt FROM bots WHERE bot_type = 'feedback'")
        return {
            "users": int(u["cnt"]) if u else 0,
            "users_today": int(u_today["cnt"]) if u_today else 0,
            "vip": int(v["cnt"]) if v else 0,
            "bots": int(b["cnt"]) if b else 0,
            "shop": int(b_shop["cnt"]) if b_shop else 0,
            "movie": int(b_movie["cnt"]) if b_movie else 0,
            "music": int(b_music["cnt"]) if b_music else 0,
            "ai": int(b_ai["cnt"]) if b_ai else 0,
            "feedback": int(b_fb["cnt"]) if b_fb else 0,
        }
