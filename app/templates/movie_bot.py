from aiogram import Dispatcher, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app.db import Database


class AddMovieState(StatesGroup):
    code = State()
    title = State()
    description = State()
    video = State()


def build_movie_dispatcher(bot_record: dict, db: Database) -> Dispatcher:
    bot_id = bot_record["id"]
    owner_id = bot_record["owner_id"]
    title = bot_record["title"]

    dp = Dispatcher()
    router = Router()

    def home_kb(is_owner: bool) -> InlineKeyboardMarkup:
        rows = [
            [
                InlineKeyboardButton(text="🔥 Top kinolar", callback_data="movie:top"),
                InlineKeyboardButton(text="🆕 Yangi kinolar", callback_data="movie:list"),
            ]
        ]
        if is_owner:
            rows.append(
                [InlineKeyboardButton(text="🛠 Admin panel", callback_data="movie:admin")]
            )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    def admin_kb() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="➕ Kino qo'shish (video/fayl)", callback_data="movie:add")],
                [InlineKeyboardButton(text="📋 Kinolar ro'yxati", callback_data="movie:list")],
                [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="movie:home")],
            ]
        )

    async def send_movie(target: Message, movie: dict) -> None:
        caption = f"🎬 <b>{movie['title']}</b>\n🔢 Kod: <code>{movie['code']}</code>"
        if movie.get("description"):
            caption += f"\n\n{movie['description']}"
        file_id = movie["video_file_id"]
        try:
            await target.answer_video(file_id, caption=caption)
        except Exception:
            await target.answer_document(file_id, caption=caption)

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        user_name = message.from_user.first_name or "Do'stim"
        text = (
            f"👋 Assalomu alaykum, <b>{user_name}</b>!\n\n"
            f"🎬 <b>{title}</b> ga xush kelibsiz.\n\n"
            "<blockquote>"
            "🔢 Kino <b>kodini</b> yuboring — kino darhol keladi\n"
            "🔎 Yoki kino <b>nomini</b> yozing — qidirib topaman"
            "</blockquote>"
        )
        await message.answer(text, reply_markup=home_kb(message.from_user.id == owner_id))

    @router.callback_query(F.data == "movie:home")
    async def cb_home(call: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        user_name = call.from_user.first_name or "Do'stim"
        text = (
            f"👋 Assalomu alaykum, <b>{user_name}</b>!\n\n"
            f"🎬 <b>{title}</b> ga xush kelibsiz.\n\n"
            "<blockquote>"
            "🔢 Kino <b>kodini</b> yuboring — kino darhol keladi\n"
            "🔎 Yoki kino <b>nomini</b> yozing — qidirib topaman"
            "</blockquote>"
        )
        await call.message.edit_text(text, reply_markup=home_kb(call.from_user.id == owner_id))
        await call.answer()

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("⛔ Bu bo'lim faqat bot egasi uchun.")
            return
        await message.answer("🛠 <b>Kino bot admin paneli</b>", reply_markup=admin_kb())

    @router.callback_query(F.data == "movie:admin")
    async def cb_admin(call: CallbackQuery) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        await call.message.edit_text("🛠 <b>Kino bot admin paneli</b>", reply_markup=admin_kb())
        await call.answer()

    @router.callback_query(F.data.in_(("movie:list", "movie:top")))
    async def list_movies(call: CallbackQuery) -> None:
        movies = await db.list_movies(bot_id)
        if not movies:
            await call.message.answer("📭 Hozircha kinolar qo'shilmagan.")
            await call.answer()
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"🎬 [{m['code']}] {m['title']}"[:60],
                        callback_data=f"movie:get:{m['code']}",
                    )
                ]
                for m in movies[:15]
            ]
        )
        header = "🔥 <b>Top kinolar:</b>" if call.data == "movie:top" else "🆕 <b>Yangi kinolar:</b>"
        await call.message.answer(header, reply_markup=kb)
        await call.answer()

    @router.callback_query(F.data.startswith("movie:get:"))
    async def cb_get_movie(call: CallbackQuery) -> None:
        code = call.data.split(":", 2)[2]
        movie = await db.get_movie_by_code(bot_id, code)
        if not movie:
            await call.answer("Kino topilmadi", show_alert=True)
            return
        await send_movie(call.message, movie)
        await call.answer()

    @router.callback_query(F.data == "movie:add")
    async def add_movie_start(call: CallbackQuery, state: FSMContext) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        await state.set_state(AddMovieState.code)
        await call.message.answer("🔢 Kino kodini yuboring (masalan: <code>101</code>):")
        await call.answer()

    @router.message(AddMovieState.code)
    async def add_movie_code(message: Message, state: FSMContext) -> None:
        await state.update_data(code=(message.text or "").strip())
        await state.set_state(AddMovieState.title)
        await message.answer("📝 Kino nomini yuboring:")

    @router.message(AddMovieState.title)
    async def add_movie_title(message: Message, state: FSMContext) -> None:
        await state.update_data(title=(message.text or "").strip())
        await state.set_state(AddMovieState.description)
        await message.answer("ℹ️ Qisqacha ma'lumot yuboring (yoki <code>-</code> yozing):")

    @router.message(AddMovieState.description)
    async def add_movie_desc(message: Message, state: FSMContext) -> None:
        desc = "" if (message.text or "").strip() == "-" else (message.text or "").strip()
        await state.update_data(description=desc)
        await state.set_state(AddMovieState.video)
        await message.answer(
            "🎬 Endi kino <b>videosini</b> yoki <b>fayl ko'rinishidagi video (.mkv/.mp4)</b> ni yuboring "
            "(yoki forward qiling):"
        )

    @router.message(AddMovieState.video, F.video)
    async def add_movie_video(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        await db.add_movie(
            bot_id=bot_id,
            code=data["code"],
            title=data["title"],
            description=data["description"],
            video_file_id=message.video.file_id,
        )
        await state.clear()
        await message.answer(
            f"✅ Kino saqlandi! Kod: <code>{data['code']}</code>",
            reply_markup=admin_kb(),
        )

    @router.message(AddMovieState.video, F.document)
    async def add_movie_document(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        await db.add_movie(
            bot_id=bot_id,
            code=data["code"],
            title=data["title"],
            description=data["description"],
            video_file_id=message.document.file_id,
        )
        await state.clear()
        await message.answer(
            f"✅ Fayl-kino saqlandi! Kod: <code>{data['code']}</code>",
            reply_markup=admin_kb(),
        )

    @router.message(AddMovieState.video)
    async def add_movie_video_invalid(message: Message) -> None:
        await message.answer("Iltimos, video yoki fayl (.mkv / .mp4) yuboring.")

    @router.message(F.text)
    async def find_movie(message: Message) -> None:
        query = message.text.strip()
        movie = await db.get_movie_by_code(bot_id, query)
        if movie:
            await send_movie(message, movie)
            return
        results = await db.search_movies(bot_id, query)
        if not results:
            await message.answer(
                f"❌ <code>{query}</code> bo'yicha kino topilmadi. Boshqa kod yoki nom yozing."
            )
            return
        if len(results) == 1:
            await send_movie(message, results[0])
            return
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text=f"🎬 [{m['code']}] {m['title']}"[:60],
                        callback_data=f"movie:get:{m['code']}",
                    )
                ]
                for m in results
            ]
        )
        await message.answer("🔎 <b>Topilgan kinolar:</b>", reply_markup=kb)

    dp.include_router(router)
    return dp
