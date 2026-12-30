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

    def admin_kb() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="➕ Kino qo'shish", callback_data="movie:add")],
                [InlineKeyboardButton(text="📋 Kinolar ro'yxati", callback_data="movie:list")],
            ]
        )

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        text = (
            f"✨ <b>Assalomu alaykum!</b>\n"
            f"🎬 <b>{title}</b> kino olamiga xush kelibsiz!\n\n"
            f"🔎 Kino ko'rish uchun uning <b>kodini</b> yuboring (masalan: <code>101</code>)\n"
            f"⚡ Tezkor va sifatli kinolar faqat siz uchun!"
        )
        kb = admin_kb() if message.from_user.id == owner_id else None
        await message.answer(text, reply_markup=kb)

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("Bu bo'lim faqat bot egasi uchun.")
            return
        await message.answer("⚙️ <b>Kino bot admin paneli</b>", reply_markup=admin_kb())

    @router.callback_query(F.data == "movie:list")
    async def list_movies(call: CallbackQuery) -> None:
        movies = await db.list_movies(bot_id)
        if not movies:
            await call.message.answer("Hozircha kinolar qo'shilmagan.")
            await call.answer()
            return
        lines = ["🎬 <b>So'nggi kinolar:</b>\n"]
        for m in movies:
            lines.append(f"• Kod: <code>{m['code']}</code> — {m['title']}")
        await call.message.answer("\n".join(lines))
        await call.answer()

    @router.callback_query(F.data == "movie:add")
    async def add_movie_start(call: CallbackQuery, state: FSMContext) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        await state.set_state(AddMovieState.code)
        await call.message.answer("Kino kodini yuboring (masalan: <code>101</code>):")
        await call.answer()

    @router.message(AddMovieState.code)
    async def add_movie_code(message: Message, state: FSMContext) -> None:
        await state.update_data(code=(message.text or "").strip())
        await state.set_state(AddMovieState.title)
        await message.answer("Kino nomini yuboring:")

    @router.message(AddMovieState.title)
    async def add_movie_title(message: Message, state: FSMContext) -> None:
        await state.update_data(title=(message.text or "").strip())
        await state.set_state(AddMovieState.description)
        await message.answer("Qisqacha ma'lumot yuboring (yoki `-` yozing):")

    @router.message(AddMovieState.description)
    async def add_movie_desc(message: Message, state: FSMContext) -> None:
        desc = "" if (message.text or "").strip() == "-" else (message.text or "").strip()
        await state.update_data(description=desc)
        await state.set_state(AddMovieState.video)
        await message.answer("Endi kino videosini yuboring (yoki forward qiling):")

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

    @router.message(AddMovieState.video)
    async def add_movie_video_invalid(message: Message) -> None:
        await message.answer("Iltimos, video fayl yuboring.")

    @router.message(F.text)
    async def find_movie(message: Message) -> None:
        code = message.text.strip()
        movie = await db.get_movie_by_code(bot_id, code)
        if not movie:
            await message.answer(
                f"❌ <code>{code}</code> kodli kino topilmadi. Boshqa kod kiriting."
            )
            return
        caption = f"🎬 <b>{movie['title']}</b>\nKod: <code>{movie['code']}</code>"
        if movie.get("description"):
            caption += f"\n\n{movie['description']}"
        await message.answer_video(movie["video_file_id"], caption=caption)

    dp.include_router(router)
    return dp
