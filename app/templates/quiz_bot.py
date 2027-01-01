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

DEFAULT_QUESTIONS = [
    ("O'zbekiston poytaxti qaysi shahar?", ["Samarqand", "Toshkent", "Buxoro", "Xiva"], 1),
    ("1 soatda necha daqiqa bor?", ["30", "45", "60", "90"], 2),
    ("Eng katta sayyora qaysi?", ["Mars", "Yer", "Yupiter", "Venera"], 2),
]


class QuizState(StatesGroup):
    idx = State()
    score = State()


def build_quiz_dispatcher(bot_record: dict) -> Dispatcher:
    owner_id = bot_record["owner_id"]
    title = bot_record["title"]

    dp = Dispatcher()
    router = Router()

    async def send_question(target: Message, state: FSMContext, idx: int) -> None:
        if idx >= len(DEFAULT_QUESTIONS):
            data = await state.get_data()
            score = data.get("score", 0)
            await state.clear()
            kb = InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="🔄 Qayta o'ynash", callback_data="qz:start")]
                ]
            )
            await target.answer(
                f"🏆 <b>Test yakunlandi!</b>\n\n"
                f"✅ To'g'ri javoblar: <b>{score} / {len(DEFAULT_QUESTIONS)}</b>\n"
                "Yana urinib ko'rish uchun tugmani bosing!",
                reply_markup=kb,
            )
            return

        q_text, options, _ = DEFAULT_QUESTIONS[idx]
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text=opt, callback_data=f"qz:ans:{idx}:{i}")]
                for i, opt in enumerate(options)
            ]
        )
        await target.answer(
            f"❓ <b>Savol {idx + 1}/{len(DEFAULT_QUESTIONS)}:</b>\n\n{q_text}",
            reply_markup=kb,
        )

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🎮 Testni boshlash", callback_data="qz:start")]
            ]
        )
        await message.answer(
            f"🎮 <b>{title}</b> — Viktorina / Test botiga xush kelibsiz!\n\n"
            "Bilimingizni sinab ko'rish uchun <b>Testni boshlash</b> tugmasini bosing!",
            reply_markup=kb,
        )

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("Bu bo'lim faqat bot egasi uchun.")
            return
        await message.answer(
            f"⚙️ <b>{title} — Admin panel</b>\n\n"
            f"📝 Hozirgi savollar soni: <b>{len(DEFAULT_QUESTIONS)}</b> ta"
        )

    @router.callback_query(F.data == "qz:start")
    async def cb_start(call: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(QuizState.idx)
        await state.update_data(idx=0, score=0)
        await send_question(call.message, state, 0)
        await call.answer()

    @router.callback_query(F.data.startswith("qz:ans:"))
    async def cb_answer(call: CallbackQuery, state: FSMContext) -> None:
        _, _, idx_s, ans_s = call.data.split(":")
        idx, ans = int(idx_s), int(ans_s)
        _, options, correct = DEFAULT_QUESTIONS[idx]
        data = await state.get_data()
        score = int(data.get("score", 0))
        if ans == correct:
            score += 1
            await call.answer("✅ To'g'ri!", show_alert=False)
        else:
            await call.answer(f"❌ Noto'g'ri! To'g'ri javob: {options[correct]}", show_alert=False)
        await state.update_data(idx=idx + 1, score=score)
        await send_question(call.message, state, idx + 1)

    dp.include_router(router)
    return dp
