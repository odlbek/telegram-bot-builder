from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramUnauthorizedError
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
from app.manager import BotManager

TEXTS = {
    "uz": {
        "welcome": (
            "✨ <b>Assalomu alaykum!</b>\n"
            "🚀 <b>Soluvine Bot Builder</b> platformasiga xush kelibsiz!\n\n"
            "Bu yerda siz bir satr kod yozmasdan, atigi <b>1 daqiqada</b> "
            "o'zingizning shaxsiy Telegram botingizni yaratishingiz mumkin:\n\n"
            "🛍 <b>Savdo bot</b> — katalog, savatcha va buyurtmalar\n"
            "🎬 <b>Kino bot</b> — kod orqali tezkor kino qidiruv\n"
            "🎵 <b>Musiqa bot</b> — qo'shiq va ijrochi qidiruvi\n"
            "🤖 <b>AI Yordamchi</b> — Gemini sun'iy intellekt bilan suhbat\n\n"
            "💎 <i>Barcha funksiyalar bepul va cheksiz!</i>"
        ),
        "choose_action": "👇 Kerakli bo'limni tanlang:",
        "btn_new": "✨ Yangi bot yaratish",
        "btn_list": "📋 Mening botlarim",
        "btn_miniapp": "🌐 Mini App (Katalog)",
        "btn_lang": "🌍 Til / Language",
        "btn_help": "❓ Yordam",
        "btn_back": "⬅️ Orqaga",
        "choose_type": "🎯 <b>Qaysi turdagi bot yaratmoqchisiz?</b>",
        "type_shop": "🛍 Savdo bot",
        "type_movie": "🎬 Kino bot",
        "type_music": "🎵 Musiqa bot",
        "type_ai": "🤖 AI Yordamchi bot",
        "ask_token": (
            "✅ Tanlandi: <b>{label}</b>\n\n"
            "Endi @BotFather dan olgan <b>bot tokeningizni</b> shu yerga yuboring:\n"
            "<i>(Bekor qilish uchun /start bosing)</i>"
        ),
        "bad_token": "❌ Token noto'g'ri ko'rinadi. @BotFather dan olingan to'liq tokenni yuboring:",
        "exists_token": "⚠️ Bu bot allaqachon qo'shilgan!",
        "invalid_token": "❌ Token yaroqsiz. Qaytadan tekshirib yuboring:",
        "ask_ai_key": (
            "✅ Token tasdiqlandi: @{username}\n\n"
            "Agar o'zingizning <b>Gemini API kalitingiz</b> bo'lsa yuboring.\n"
            "Serverning umumiy kalitini ishlatish uchun <code>skip</code> deb yozing:"
        ),
        "created": (
            "🎉 <b>Botingiz muvaffaqiyatli yaratildi va ishga tushdi!</b>\n\n"
            "🤖 Bot: @{username}\n"
            "📂 Turi: {label}\n\n"
            "Boshqarish uchun botingizga kirib <code>/admin</code> (yoki AI bot uchun shunchaki savol) yozing."
        ),
        "no_bots": "📭 Sizda hali yaratilgan botlar yo'q.",
        "my_bots": "📋 <b>Mening botlarim:</b>",
        "status_on": "🟢 Ishlayapti",
        "status_off": "🔴 To'xtatilgan",
        "btn_stop": "⏸ To'xtatish",
        "btn_start": "▶️ Ishga tushirish",
        "btn_aikey": "🔑 Gemini API key yangilash",
        "btn_del": "🗑 O'chirish",
        "ask_new_aikey": "Yangi Gemini API kalitini yuboring (umumiy kalitga qaytish uchun <code>default</code> deb yozing):",
        "aikey_updated": "✅ API kalit yangilandi va bot qayta ishga tushirildi!",
        "choose_lang": "🌍 <b>Tilni tanlang / Choose language / Выберите язык:</b>",
        "lang_saved": "✅ Til o'zbek tiliga o'zgartirildi!",
        "help": (
            "❓ <b>Yordam va Buyruqlar</b>\n\n"
            "• /start — Bosh menyu\n"
            "• /new — Yangi bot yaratish\n"
            "• /mybots — Mening botlarim\n"
            "• /lang — Tilni o'zgartirish\n"
            "• /help — Yordam\n\n"
            "📌 <b>Qanday boshlash kerak?</b>\n"
            "1. @BotFather dan <code>/newbot</code> orqali token oling.\n"
            "2. <b>Yangi bot yaratish</b> tugmasini bosib shablon tanlang.\n"
            "3. Tokenni yuboring — botingiz darhol ishga tushadi!"
        ),
    },
    "en": {
        "welcome": (
            "✨ <b>Hello!</b>\n"
            "🚀 Welcome to <b>Soluvine Bot Builder</b>!\n\n"
            "Create your own Telegram bot in just <b>1 minute</b> without writing a single line of code:\n\n"
            "🛍 <b>Shop Bot</b> — catalog, cart & orders\n"
            "🎬 <b>Movie Bot</b> — instant movie search by code\n"
            "🎵 <b>Music Bot</b> — search & play tracks\n"
            "🤖 <b>AI Assistant</b> — powered by Gemini AI\n\n"
            "💎 <i>Completely free and unlimited!</i>"
        ),
        "choose_action": "👇 Choose an option:",
        "btn_new": "✨ Create New Bot",
        "btn_list": "📋 My Bots",
        "btn_miniapp": "🌐 Mini App (Catalog)",
        "btn_lang": "🌍 Language",
        "btn_help": "❓ Help",
        "btn_back": "⬅️ Back",
        "choose_type": "🎯 <b>Which type of bot do you want to create?</b>",
        "type_shop": "🛍 Shop Bot",
        "type_movie": "🎬 Movie Bot",
        "type_music": "🎵 Music Bot",
        "type_ai": "🤖 AI Assistant Bot",
        "ask_token": (
            "✅ Selected: <b>{label}</b>\n\n"
            "Now send your <b>bot token</b> from @BotFather:\n"
            "<i>(Send /start to cancel)</i>"
        ),
        "bad_token": "❌ Invalid token format. Please send the full token from @BotFather:",
        "exists_token": "⚠️ This bot is already added!",
        "invalid_token": "❌ Token is invalid. Please check and try again:",
        "ask_ai_key": (
            "✅ Token verified: @{username}\n\n"
            "Send your own <b>Gemini API key</b> if you have one.\n"
            "Or send <code>skip</code> to use the default server key:"
        ),
        "created": (
            "🎉 <b>Your bot has been created and started!</b>\n\n"
            "🤖 Bot: @{username}\n"
            "📂 Type: {label}\n\n"
            "Open your bot and send <code>/admin</code> (or just ask a question for AI bot)."
        ),
        "no_bots": "📭 You don't have any bots yet.",
        "my_bots": "📋 <b>My Bots:</b>",
        "status_on": "🟢 Running",
        "status_off": "🔴 Stopped",
        "btn_stop": "⏸ Stop",
        "btn_start": "▶️ Start",
        "btn_aikey": "🔑 Update Gemini API key",
        "btn_del": "🗑 Delete",
        "ask_new_aikey": "Send the new Gemini API key (or <code>default</code> to use server key):",
        "aikey_updated": "✅ API key updated and bot restarted!",
        "choose_lang": "🌍 <b>Tilni tanlang / Choose language / Выберите язык:</b>",
        "lang_saved": "✅ Language changed to English!",
        "help": (
            "❓ <b>Help & Commands</b>\n\n"
            "• /start — Main menu\n"
            "• /new — Create a new bot\n"
            "• /mybots — My bots\n"
            "• /lang — Change language\n"
            "• /help — Help\n\n"
            "📌 <b>How to start?</b>\n"
            "1. Get a token from @BotFather using <code>/newbot</code>.\n"
            "2. Tap <b>Create New Bot</b> and pick a template.\n"
            "3. Send the token — your bot goes live immediately!"
        ),
    },
    "ru": {
        "welcome": (
            "✨ <b>Здравствуйте!</b>\n"
            "🚀 Добро пожаловать в <b>Soluvine Bot Builder</b>!\n\n"
            "Создайте собственного Telegram-бота за <b>1 минуту</b> без единой строчки кода:\n\n"
            "🛍 <b>Магазин-бот</b> — каталог, корзина и заказы\n"
            "🎬 <b>Кино-бот</b> — быстрый поиск фильмов по коду\n"
            "🎵 <b>Музыка-бот</b> — поиск и отправка треков\n"
            "🤖 <b>AI-помощник</b> — на базе Gemini AI\n\n"
            "💎 <i>Полностью бесплатно и без ограничений!</i>"
        ),
        "choose_action": "👇 Выберите нужный раздел:",
        "btn_new": "✨ Создать нового бота",
        "btn_list": "📋 Мои боты",
        "btn_miniapp": "🌐 Mini App (Каталог)",
        "btn_lang": "🌍 Язык / Language",
        "btn_help": "❓ Помощь",
        "btn_back": "⬅️ Назад",
        "choose_type": "🎯 <b>Какого бота вы хотите создать?</b>",
        "type_shop": "🛍 Магазин-бот",
        "type_movie": "🎬 Кино-бот",
        "type_music": "🎵 Музыка-бот",
        "type_ai": "🤖 AI-помощник",
        "ask_token": (
            "✅ Выбрано: <b>{label}</b>\n\n"
            "Теперь отправьте <b>токен бота</b> от @BotFather:\n"
            "<i>(Для отмены нажмите /start)</i>"
        ),
        "bad_token": "❌ Неверный формат токена. Отправьте полный токен от @BotFather:",
        "exists_token": "⚠️ Этот бот уже добавлен!",
        "invalid_token": "❌ Токен недействителен. Проверьте и попробуйте снова:",
        "ask_ai_key": (
            "✅ Токен подтверждён: @{username}\n\n"
            "Отправьте ваш <b>Gemini API ключ</b>, если он у вас есть.\n"
            "Или напишите <code>skip</code>, чтобы использовать общий ключ:"
        ),
        "created": (
            "🎉 <b>Ваш бот успешно создан и запущен!</b>\n\n"
            "🤖 Бот: @{username}\n"
            "📂 Тип: {label}\n\n"
            "Откройте бота и отправьте <code>/admin</code> (или просто вопрос для AI-бота)."
        ),
        "no_bots": "📭 У вас пока нет созданных ботов.",
        "my_bots": "📋 <b>Мои боты:</b>",
        "status_on": "🟢 Работает",
        "status_off": "🔴 Остановлен",
        "btn_stop": "⏸ Остановить",
        "btn_start": "▶️ Запустить",
        "btn_aikey": "🔑 Обновить Gemini API ключ",
        "btn_del": "🗑 Удалить",
        "ask_new_aikey": "Отправьте новый Gemini API ключ (или <code>default</code> для общего ключа):",
        "aikey_updated": "✅ API ключ обновлён и бот перезапущен!",
        "choose_lang": "🌍 <b>Tilni tanlang / Choose language / Выберите язык:</b>",
        "lang_saved": "✅ Язык изменён на русский!",
        "help": (
            "❓ <b>Помощь и команды</b>\n\n"
            "• /start — Главное меню\n"
            "• /new — Создать нового бота\n"
            "• /mybots — Мои боты\n"
            "• /lang — Сменить язык\n"
            "• /help — Помощь\n\n"
            "📌 <b>Как начать?</b>\n"
            "1. Получите токен у @BotFather через <code>/newbot</code>.\n"
            "2. Нажмите <b>Создать нового бота</b> и выберите шаблон.\n"
            "3. Отправьте токен — бот сразу начнёт работать!"
        ),
    },
}


class CreateBotState(StatesGroup):
    token = State()
    ai_key = State()


class UpdateAiKeyState(StatesGroup):
    ai_key = State()


def build_builder_dispatcher(db: Database, manager: BotManager) -> Dispatcher:
    dp = Dispatcher()
    router = Router()

    def t(lang: str, key: str) -> str:
        return TEXTS.get(lang, TEXTS["uz"]).get(key, key)

    def type_label(lang: str, bot_type: str) -> str:
        return t(lang, f"type_{bot_type}")

    def home_kb(lang: str) -> InlineKeyboardMarkup:
        rows = [
            [InlineKeyboardButton(text=t(lang, "btn_new"), callback_data="b:new")],
            [InlineKeyboardButton(text=t(lang, "btn_list"), callback_data="b:list")],
        ]
        base_url = manager.settings.webhook_base_url
        if base_url:
            rows.append(
                [
                    InlineKeyboardButton(
                        text=t(lang, "btn_miniapp"),
                        web_app=WebAppInfo(url=f"{base_url}/webapp"),
                    )
                ]
            )
        rows.append(
            [
                InlineKeyboardButton(text=t(lang, "btn_lang"), callback_data="b:lang"),
                InlineKeyboardButton(text=t(lang, "btn_help"), callback_data="b:help"),
            ]
        )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    def types_kb(lang: str) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text=t(lang, "type_shop"), callback_data="b:type:shop"),
                    InlineKeyboardButton(text=t(lang, "type_movie"), callback_data="b:type:movie"),
                ],
                [
                    InlineKeyboardButton(text=t(lang, "type_music"), callback_data="b:type:music"),
                    InlineKeyboardButton(text=t(lang, "type_ai"), callback_data="b:type:ai"),
                ],
                [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="b:home")],
            ]
        )

    def lang_kb() -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="🇺🇿 O'zbek", callback_data="b:setlang:uz"),
                    InlineKeyboardButton(text="🇬🇧 English", callback_data="b:setlang:en"),
                    InlineKeyboardButton(text="🇷🇺 Русский", callback_data="b:setlang:ru"),
                ],
                [InlineKeyboardButton(text="⬅️", callback_data="b:home")],
            ]
        )

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        lang = await db.get_user_lang(message.from_user.id)
        await message.answer(t(lang, "welcome"), reply_markup=home_kb(lang))

    @router.message(Command("new"))
    async def cmd_new(message: Message, state: FSMContext) -> None:
        await state.clear()
        lang = await db.get_user_lang(message.from_user.id)
        await message.answer(t(lang, "choose_type"), reply_markup=types_kb(lang))

    @router.message(Command("mybots"))
    async def cmd_mybots(message: Message, state: FSMContext) -> None:
        await state.clear()
        lang = await db.get_user_lang(message.from_user.id)
        bots = await db.list_bots_by_owner(message.from_user.id)
        if not bots:
            await message.answer(t(lang, "no_bots"), reply_markup=home_kb(lang))
            return
        rows = [
            [
                InlineKeyboardButton(
                    text=f"{'🟢' if b['is_active'] else '🔴'} @{b['bot_username']} ({type_label(lang, b['bot_type'])})",
                    callback_data=f"b:manage:{b['id']}",
                )
            ]
            for b in bots
        ]
        rows.append([InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="b:home")])
        await message.answer(t(lang, "my_bots"), reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))

    @router.message(Command("lang"))
    async def cmd_lang(message: Message) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        await message.answer(t(lang, "choose_lang"), reply_markup=lang_kb())

    @router.message(Command("help"))
    async def cmd_help(message: Message) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        await message.answer(t(lang, "help"), reply_markup=home_kb(lang))

    @router.callback_query(F.data == "b:home")
    async def cb_home(call: CallbackQuery, state: FSMContext) -> None:
        await state.clear()
        lang = await db.get_user_lang(call.from_user.id)
        await call.message.edit_text(t(lang, "welcome"), reply_markup=home_kb(lang))
        await call.answer()

    @router.callback_query(F.data == "b:lang")
    async def cb_lang(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        await call.message.edit_text(t(lang, "choose_lang"), reply_markup=lang_kb())
        await call.answer()

    @router.callback_query(F.data.startswith("b:setlang:"))
    async def cb_setlang(call: CallbackQuery) -> None:
        new_lang = call.data.split(":")[2]
        await db.set_user_lang(call.from_user.id, new_lang)
        await call.answer(t(new_lang, "lang_saved"), show_alert=False)
        await call.message.edit_text(t(new_lang, "welcome"), reply_markup=home_kb(new_lang))

    @router.callback_query(F.data == "b:help")
    async def cb_help(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        await call.message.edit_text(t(lang, "help"), reply_markup=home_kb(lang))
        await call.answer()

    @router.callback_query(F.data == "b:new")
    async def cb_new(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        await call.message.edit_text(t(lang, "choose_type"), reply_markup=types_kb(lang))
        await call.answer()

    @router.callback_query(F.data.startswith("b:type:"))
    async def cb_choose_type(call: CallbackQuery, state: FSMContext) -> None:
        bot_type = call.data.split(":")[2]
        lang = await db.get_user_lang(call.from_user.id)
        await state.update_data(bot_type=bot_type)
        await state.set_state(CreateBotState.token)
        await call.message.edit_text(
            t(lang, "ask_token").format(label=type_label(lang, bot_type))
        )
        await call.answer()

    @router.message(CreateBotState.token, F.text)
    async def receive_token(message: Message, state: FSMContext) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        token = message.text.strip()
        if ":" not in token or len(token) < 25:
            await message.answer(t(lang, "bad_token"))
            return

        existing = await db.get_bot_by_token(token)
        if existing:
            await message.answer(t(lang, "exists_token"))
            await state.clear()
            return

        temp_bot = Bot(
            token=token, default=DefaultBotProperties(parse_mode=ParseMode.HTML)
        )
        try:
            me = await temp_bot.get_me()
        except TelegramUnauthorizedError:
            await message.answer(t(lang, "invalid_token"))
            return
        except Exception as exc:
            await message.answer(f"❌ Error: {exc}")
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
            await message.answer(t(lang, "ask_ai_key").format(username=me.username))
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
        lang = await db.get_user_lang(message.from_user.id)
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
            await message.answer(f"⚠️ Error: {exc}")
            return

        await message.answer(
            t(lang, "created").format(
                username=record["bot_username"],
                label=type_label(lang, record["bot_type"]),
            ),
            reply_markup=home_kb(lang),
        )

    @router.callback_query(F.data == "b:list")
    async def cb_list(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        bots = await db.list_bots_by_owner(call.from_user.id)
        if not bots:
            await call.message.edit_text(t(lang, "no_bots"), reply_markup=home_kb(lang))
            await call.answer()
            return

        rows = [
            [
                InlineKeyboardButton(
                    text=f"{'🟢' if b['is_active'] else '🔴'} @{b['bot_username']} ({type_label(lang, b['bot_type'])})",
                    callback_data=f"b:manage:{b['id']}",
                )
            ]
            for b in bots
        ]
        rows.append([InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="b:home")])
        await call.message.edit_text(
            t(lang, "my_bots"),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()

    @router.callback_query(F.data.startswith("b:manage:"))
    async def cb_manage(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        bot_id = int(call.data.split(":")[2])
        b = await db.get_bot(bot_id)
        if not b or b["owner_id"] != call.from_user.id:
            await call.answer("Not found", show_alert=True)
            return

        status_text = t(lang, "status_on") if b["is_active"] else t(lang, "status_off")
        toggle_label = t(lang, "btn_stop") if b["is_active"] else t(lang, "btn_start")
        rows = [[InlineKeyboardButton(text=toggle_label, callback_data=f"b:toggle:{bot_id}")]]
        if b["bot_type"] == "ai":
            rows.append(
                [InlineKeyboardButton(text=t(lang, "btn_aikey"), callback_data=f"b:aikey:{bot_id}")]
            )
        rows.append([InlineKeyboardButton(text=t(lang, "btn_del"), callback_data=f"b:del:{bot_id}")])
        rows.append([InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="b:list")])

        await call.message.edit_text(
            f"🤖 <b>@{b['bot_username']}</b>\n"
            f"📂 {type_label(lang, b['bot_type'])}\n"
            f"⚡ {status_text}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=rows),
        )
        await call.answer()

    @router.callback_query(F.data.startswith("b:toggle:"))
    async def cb_toggle(call: CallbackQuery) -> None:
        bot_id = int(call.data.split(":")[2])
        b = await db.get_bot(bot_id)
        if not b or b["owner_id"] != call.from_user.id:
            await call.answer("Not found", show_alert=True)
            return

        new_state = not bool(b["is_active"])
        await db.set_bot_active(bot_id, new_state)
        b["is_active"] = 1 if new_state else 0
        if new_state:
            await manager.start_bot(b)
            await call.answer("🟢")
        else:
            await manager.stop_bot(bot_id)
            await call.answer("🔴")

        await cb_manage(call)

    @router.callback_query(F.data.startswith("b:aikey:"))
    async def cb_ai_key_start(call: CallbackQuery, state: FSMContext) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        bot_id = int(call.data.split(":")[2])
        await state.update_data(edit_bot_id=bot_id)
        await state.set_state(UpdateAiKeyState.ai_key)
        await call.message.answer(t(lang, "ask_new_aikey"))
        await call.answer()

    @router.message(UpdateAiKeyState.ai_key, F.text)
    async def cb_ai_key_save(message: Message, state: FSMContext) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        data = await state.get_data()
        bot_id = data["edit_bot_id"]
        val = message.text.strip()
        new_key = None if val.lower() in ("default", "skip", "-") else val
        await db.update_bot_ai_key(bot_id, new_key)
        b = await db.get_bot(bot_id)
        if b and b["is_active"]:
            await manager.start_bot(b)
        await state.clear()
        await message.answer(t(lang, "aikey_updated"))

    @router.callback_query(F.data.startswith("b:del:"))
    async def cb_delete(call: CallbackQuery) -> None:
        bot_id = int(call.data.split(":")[2])
        b = await db.get_bot(bot_id)
        if not b or b["owner_id"] != call.from_user.id:
            await call.answer("Not found", show_alert=True)
            return
        await manager.stop_bot(bot_id)
        await db.delete_bot(bot_id, call.from_user.id)
        await call.answer("🗑")
        await cb_list(call)

    dp.include_router(router)
    return dp
