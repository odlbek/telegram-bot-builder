from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramUnauthorizedError
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app.db import Database
from app.manager import BotManager

BOT_TYPE_LABELS = {
    "shop": "🛍 Savdo bot",
    "movie": "🎬 Kino bot",
    "music": "🎵 Musiqa bot",
    "ai": "🤖 AI yordamchi bot",
}


class CreateBotState(StatesGroup):
    token = State()
    ai_key = State()


class UpdateAiKeyState(StatesGroup):
    ai_key = State()


def build_builder_dispatcher(db: Database, manager: BotManager) -> Dispatcher:
    dp = Dispatcher()
    router = Router()

    def home_kb() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="➕ Yangi bot yaratish", callback_data="b:new")],
                [InlineKeyboardButton(text="📋 Mening botlarim", callback_data="b:list")],
            ]
        )

    def types_kb() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🛍 Savdo bot", callback_data="b:type:shop")],
                [InlineKeyboardButton(text="🎬 Kino bot", callback_data="b:type:movie")],
                [InlineKeyboardButton(text="🎵 Musiqa bot", callback_data="b:type:music")],
                [InlineKeyboardButton(text="🤖 AI yordamchi bot", callback_data="b:type:ai")],
                [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="b:home")],
            ]
        )

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "👋 <b>Telegram Bot Builder</b>ga xush kelibsiz!\n\n"
            "Kod yozmasdan o'zingizga <b>Savdo</b>, <b>Kino</b>, <b>Musiqa</b> "
            "yoki <b>AI yordamchi</b> bot yarating.\n\n"
            "Limit yo'q — hamma uchun bepul!",
            reply_markup=home_kb(),
        )

    @router.callback_query(F.data == "b:home")
    async def cb_home(call: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        await call.message.edit_text(
            "Kerakli bo'limni tanlang:", reply_markup=home_kb()
        )
        await call.answer()

    @router.callback_query(F.data == "b:new")
    async def cb_new(call: CallbackQuery) -> None:
        await call.message.edit_text(
            "Qaysi turdagi bot yaratmoqchisiz?", reply_markup=types_kb()
        )
        await call.answer()

    @router.callback_query(F.data.startswith("b:type:"))
    async def cb_choose_type(call: CallbackQuery, state: FSMContext) -> None:
        bot_type = call.data.split(":")[2]
        await state.update_data(bot_type=bot_type)
        await state.set_state(CreateBotState.token)
        await call.message.edit_text(
            f"Tanlandi: <b>{BOT_TYPE_LABELS[bot_type]}</b>\n\n"
            "Endi @BotFather dan olgan <b>bot tokeningizni</b> shu yerga yuboring:\n"
            "<i>(Bekor qilish uchun /start bosing)</i>"
        )
        await call.answer()

    @router.message(CreateBotState.token, F.text)
    async def receive_token(message: Message, state: FSMContext) -> None:
        token = message.text.strip()
        if ":" not in token or len(token) < 25:
            await message.answer(
                "❌ Token noto'g'ri ko'rinadi. @BotFather dan olingan to'liq tokenni yuboring:"
            )
            return

        existing = await db.get_bot_by_token(token)
        if existing:
            await message.answer("⚠️ Bu bot allaqachon qo'shilgan!")
            await state.clear()
            return

        # Tokenni Telegram orqali tekshirish
        temp_bot = Bot(
            token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        try:
            me = await temp_bot.get_me()
        except TelegramUnauthorizedError:
            await message.answer("❌ Token yaroqsiz. Qaytadan tekshirib yuboring:")
            return
        except Exception as exc:
            await message.answer(f"❌ Tekshirishda xatolik: {exc}")
            return
        finally:
            await temp_bot.session.close()

        data = await state.get_data()
        bot_type = data["bot_type"]
        await state.update_data(
            token=token, username=me.username, title=me.first_name or me.username
        )

        if bot_type == "ai":
            await state.set_state(CreateBotState.ai_key)
            await message.answer(
                f"✅ Token tasdiqlandi: @{me.username}\n\n"
                "Agar o'zingizning <b>Gemini API kalitingiz</b> bo'lsa yuboring.\n"
                "Serverning umumiy kalitini ishlatish uchun <code>skip</code> deb yozing:"
            )
            return

        await _finalize_bot_creation(message, state, ai_api_key=None)

    @router.message(CreateBotState.ai_key, F.text)
    async def receive_ai_key(message: Message, state: FSMContext) -> None:
        text = message.text.strip()
        ai_key = None if text.lower() in ("skip", "-", "yoq") else text
        await _finalize_bot_creation(message, state, ai_api_key=ai_key)

    async def _finalize_bot_creation(
        message: Message, state: FSMContext, ai_api_key: str | None
    ) -> None:
        data = await state.get_data()
        record = await db.create_bot(
            owner_id=message.from_user.id,
            bot_token=data["token"],
            bot_username=data["username"],
            bot_type=data["bot_type"],
            title=data["title"],
            ai_api_key=ai_api_key,
        )
        await state.clear()
        try:
            await manager.start_bot(record)
        except Exception as exc:
            await message.answer(f"⚠️ Bot saqlandi, lekin ishga tushirishda xatolik: {exc}")
            return

        await message.answer(
            f"🎉 <b>Botingiz muvaffaqiyatli yaratildi va ishga tushdi!</b>\n\n"
            f"🤖 Bot: @{record['bot_username']}\n"
            f"📂 Turi: {BOT_TYPE_LABELS[record['bot_type']]}\n\n"
            f"Boshqarish uchun botingizga kirib <code>/admin</code> (yoki AI bot uchun shunchaki savol) yozing.",
            reply_markup=home_kb(),
        )

    @router.callback_query(F.data == "b:list")
    async def cb_list(call: CallbackQuery) -> None:
        bots = await db.list_bots_by_owner(call.from_user.id)
        if not bots:
            await call.message.edit_text(
                "Sizda hali yaratilgan botlar yo'q.", reply_markup=home_kb()
            )
            await call.answer()
            return

        rows = []
        for b in bots:
            status = "🟢" if b["is_active"] else "🔴"
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"{status} @{b['bot_username']} ({BOT_TYPE_LABELS[b['bot_type']]})",
                        callback_data=f"b:manage:{b['id']}",
                    )
                ]
            )
        rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="b:home")])
        await call.message.edit_text(
            "📋 <b>Mening botlarim:</b>",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()

    @router.callback_query(F.data.startswith("b:manage:"))
    async def cb_manage(call: CallbackQuery) -> None:
        bot_id = int(call.data.split(":")[2])
        b = await db.get_bot(bot_id)
        if not b or b["owner_id"] != call.from_user.id:
            await call.answer("Topilmadi", show_alert=True)
            return

        status_text = "🟢 Ishlayapti" if b["is_active"] else "🔴 To'xtatilgan"
        toggle_label = "⏸ To'xtatish" if b["is_active"] else "▶️ Ishga tushirish"
        rows = [
            [
                InlineKeyboardButton(
                    text=toggle_label, callback_data=f"b:toggle:{bot_id}"
                )
            ]
        ]
        if b["bot_type"] == "ai":
            rows.append(
                [
                    InlineKeyboardButton(
                        text="🔑 Gemini API key yangilash",
                        callback_data=f"b:aikey:{bot_id}",
                    )
                ]
            )
        rows.append(
            [InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"b:del:{bot_id}")]
        )
        rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="b:list")])

        await call.message.edit_text(
            f"🤖 <b>@{b['bot_username']}</b>\n"
            f"Turi: {BOT_TYPE_LABELS[b['bot_type']]}\n"
            f"Holati: {status_text}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()

    @router.callback_query(F.data.startswith("b:toggle:"))
    async def cb_toggle(call: CallbackQuery) -> None:
        bot_id = int(call.data.split(":")[2])
        b = await db.get_bot(bot_id)
        if not b or b["owner_id"] != call.from_user.id:
            await call.answer("Topilmadi", show_alert=True)
            return

        new_state = not bool(b["is_active"])
        await db.set_bot_active(bot_id, new_state)
        b["is_active"] = 1 if new_state else 0
        if new_state:
            await manager.start_bot(b)
            await call.answer("Bot ishga tushirildi 🟢")
        else:
            await manager.stop_bot(bot_id)
            await call.answer("Bot to'xtatildi 🔴")

        await cb_manage(call)

    @router.callback_query(F.data.startswith("b:aikey:"))
    async def cb_ai_key_start(call: CallbackQuery, state: FSMContext) -> None:
        bot_id = int(call.data.split(":")[2])
        await state.update_data(edit_bot_id=bot_id)
        await state.set_state(UpdateAiKeyState.ai_key)
        await call.message.answer(
            "Yangi Gemini API kalitini yuboring (umumiy kalitga qaytish uchun <code>default</code> deb yozing):"
        )
        await call.answer()

    @router.message(UpdateAiKeyState.ai_key, F.text)
    async def cb_ai_key_save(message: Message, state: FSMContext) -> None:
        data = await state.get_data()
        bot_id = data["edit_bot_id"]
        val = message.text.strip()
        new_key = None if val.lower() in ("default", "skip", "-") else val
        await db.update_bot_ai_key(bot_id, new_key)
        b = await db.get_bot(bot_id)
        if b and b["is_active"]:
            await manager.start_bot(b)
        await state.clear()
        await message.answer("✅ API kalit yangilandi va bot qayta ishga tushirildi!")

    @router.callback_query(F.data.startswith("b:del:"))
    async def cb_delete(call: CallbackQuery) -> None:
        bot_id = int(call.data.split(":")[2])
        b = await db.get_bot(bot_id)
        if not b or b["owner_id"] != call.from_user.id:
            await call.answer("Topilmadi", show_alert=True)
            return
        await manager.stop_bot(bot_id)
        await db.delete_bot(bot_id, call.from_user.id)
        await call.answer("Bot o'chirildi 🗑")
        await cb_list(call)

    dp.include_router(router)
    return dp
