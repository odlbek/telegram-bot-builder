from aiogram import Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from app.db import Database


class AddTrackState(StatesGroup):
    audio = State()


def build_music_dispatcher(
    bot_record: dict, db: Database, webhook_base_url: str = ""
) -> Dispatcher:
    bot_id = bot_record["id"]
    owner_id = bot_record["owner_id"]
    username = bot_record.get("bot_username") or ""
    title = bot_record["title"]

    dp = Dispatcher()
    router = Router()

    def home_kb(is_owner: bool) -> InlineKeyboardMarkup:
        rows = []
        if webhook_base_url:
            rows.append(
                [
                    InlineKeyboardButton(
                        text="🎵 Music Mini App",
                        web_app=WebAppInfo(url=f"{webhook_base_url}/music-app?bot_id={bot_id}"),
                    )
                ]
            )
        rows.append(
            [
                InlineKeyboardButton(
                    text="🤖 O'z botingizni yarating",
                    url="https://t.me/soluvine_bot",
                )
            ]
        )
        if username:
            rows.append(
                [
                    InlineKeyboardButton(
                        text="➕ Guruhga qo'shish",
                        url=f"https://t.me/{username}?startgroup=true",
                    )
                ]
            )
        if is_owner:
            rows.append(
                [InlineKeyboardButton(text="🛠 Admin panel", callback_data="music:admin")]
            )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    def admin_kb() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="➕ Qo'shiq qo'shish", callback_data="music:add")],
                [InlineKeyboardButton(text="🎧 So'nggi qo'shiqlar", callback_data="music:list")],
                [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="music:home")],
            ]
        )

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        text = (
            f"🔥 <b>@{username or title}</b> ga Xush kelibsiz!\n\n"
            "<blockquote>"
            "🎤 <b>Music &amp; Karaoke</b> — sevimli qo'shiqlaringiz bir joyda\n\n"
            "🔎 <b>Tezkor qidiruv</b> — qo'shiq nomi yoki ijrochini yozing\n\n"
            "🎧 <b>Mini App</b> — zamonaviy pleyer va trendlar"
            "</blockquote>"
        )
        await message.answer(text, reply_markup=home_kb(message.from_user.id == owner_id))

    @router.callback_query(F.data == "music:home")
    async def cb_home(call: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        text = (
            f"🔥 <b>@{username or title}</b> ga Xush kelibsiz!\n\n"
            "<blockquote>"
            "🎤 <b>Music &amp; Karaoke</b> — sevimli qo'shiqlaringiz bir joyda\n\n"
            "🔎 <b>Tezkor qidiruv</b> — qo'shiq nomi yoki ijrochini yozing\n\n"
            "🎧 <b>Mini App</b> — zamonaviy pleyer va trendlar"
            "</blockquote>"
        )
        await call.message.edit_text(text, reply_markup=home_kb(call.from_user.id == owner_id))
        await call.answer()

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("⛔ Bu bo'lim faqat bot egasi uchun.")
            return
        await message.answer("🛠 <b>Musiqa bot admin paneli</b>", reply_markup=admin_kb())

    @router.callback_query(F.data == "music:admin")
    async def cb_admin(call: CallbackQuery) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        await call.message.edit_text("🛠 <b>Musiqa bot admin paneli</b>", reply_markup=admin_kb())
        await call.answer()

    @router.callback_query(F.data == "music:add")
    async def add_track_start(call: CallbackQuery, state: FSMContext) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        await state.set_state(AddTrackState.audio)
        await call.message.answer(
            "🎵 Audio (MP3) fayl yuboring yoki forward qiling.\n"
            "Tugatish uchun /cancel yozing."
        )
        await call.answer()

    @router.message(AddTrackState.audio, Command("cancel"))
    async def cancel_add(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=admin_kb())

    @router.message(AddTrackState.audio, F.audio)
    async def save_track(message: Message) -> None:
        audio = message.audio
        track_title = audio.title or audio.file_name or "Nomsiz qo'shiq"
        artist = audio.performer or "Noma'lum"
        await db.add_track(bot_id, track_title, artist, audio.file_id)
        await message.answer(
            f"✅ Qo'shildi: <b>{artist} — {track_title}</b>\n"
            "Yana audio yuborishingiz mumkin yoki /cancel bosing."
        )

    @router.callback_query(F.data == "music:list")
    async def list_recent(call: CallbackQuery) -> None:
        tracks = await db.list_tracks(bot_id)
        if not tracks:
            await call.message.answer("📭 Hozircha qo'shiqlar yo'q.")
            await call.answer()
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"🎵 {t['artist']} — {t['title']}"[:60],
                        callback_data=f"music:get:{t['id']}",
                    )
                ]
                for t in tracks
            ]
        )
        await call.message.answer("🎧 <b>So'nggi qo'shiqlar:</b>", reply_markup=kb)
        await call.answer()

    @router.callback_query(F.data.startswith("music:get:"))
    async def send_track(call: CallbackQuery) -> None:
        track_id = int(call.data.split(":")[2])
        track = await db.get_track(bot_id, track_id)
        if not track:
            await call.answer("Topilmadi", show_alert=True)
            return
        await call.message.answer_audio(
            track["audio_file_id"],
            title=track["title"],
            performer=track["artist"],
        )
        await call.answer()

    @router.message(F.text)
    async def search_music(message: Message) -> None:
        tracks = await db.search_tracks(bot_id, message.text)
        if not tracks:
            await message.answer(
                f"❌ <b>{message.text}</b> bo'yicha qo'shiq topilmadi."
            )
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"🎵 {t['artist']} — {t['title']}"[:60],
                        callback_data=f"music:get:{t['id']}",
                    )
                ]
                for t in tracks
            ]
        )
        await message.answer("🔎 <b>Topilgan qo'shiqlar:</b>", reply_markup=kb)

    dp.include_router(router)
    return dp
