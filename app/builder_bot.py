import os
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
            "🛍 <b>Savdo bot</b> — katalog, savatcha, buyurtma va /admin\n"
            "🎬 <b>Kino bot</b> — kod orqali tezkor kino qidiruv va /admin\n"
            "🎵 <b>Musiqa bot</b> — qo'shiq/ijrochi qidiruvi va /admin\n"
            "🤖 <b>AI Yordamchi</b> — Gemini AI suhbat va /admin\n\n"
            "💎 <i>100% bepul va cheksiz!</i>"
        ),
        "btn_new": "✨ Yangi bot yaratish",
        "btn_list": "📋 Mening botlarim",
        "btn_tariffs": "💎 Tariflar",
        "btn_promo": "🎁 Promokod",
        "btn_ref": "👥 Referal",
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
            "Boshqarish uchun botingizga kirib <code>/admin</code> yozing! ⚙️"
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
        "tariffs": (
            "💎 <b>Tariflar va Narxlar</b>\n\n"
            "Sizning holatingiz: {status}\n\n"
            "🆓 <b>Bepul — 0 so'm</b>\n"
            "• Haftasiga 5 ta bot yaratish\n"
            "• 4 ta tayyor shablon (Savdo, Kino, Musiqa, AI)\n"
            "• Har 1 ta referal do'st uchun <b>+1 bepul bot</b>\n\n"
            "👑 <b>VIP (Sovg'a / Promokod orqali)</b>\n"
            "• ♾ Haftasiga cheksiz bot yaratish\n"
            "• ⚙️ Shaxsiy admin panel (/admin)\n"
            "• ⚡ Tezkor ustuvor xizmat\n"
            "• 🎁 5 ta do'st taklif qilsangiz yoki promokod kiritsangiz <b>BEPUL</b>!"
        ),
        "limit_reached": "⚠️ <b>Haftalik limitingiz tugadi!</b> ({used}/{limit} ta bot)\n\n{tariffs}",
        "ask_promo": "🎁 Promokodingizni yuboring:",
        "promo_ok": (
            "🎉 <b>Tabriklaymiz!</b>\n\n"
            "👑 Promokodingiz faollashtirildi!\n"
            "Sizga <b>VIP</b> (cheksiz bot yaratish) berildi! 🚀\n"
            "📅 Amal qilish muddati: <code>{until}</code>"
        ),
        "promo_used": "⚠️ Siz bu promokoddan allaqachon foydalangansiz.",
        "promo_bad": "❌ Bunday promokod topilmadi.",
        "ref_text": (
            "👥 <b>Referal va Sovg'a dasturi</b>\n\n"
            "• Har 1 ta taklif qilgan do'stingiz uchun: <b>+1 ta bepul bot</b>!\n"
            "• <b>5 ta do'st</b> taklif qilsangiz: <b>👑 1 oylik VIP sovg'a!</b> 🎁\n\n"
            "👤 Taklif qilganlaringiz: <b>{refs} / 5 ta</b>\n"
            "🎁 Bonus botlaringiz: <b>{bonus} ta</b>\n\n"
            "🔗 Sizning havolangiz:\n<code>{link}</code>"
        ),
        "ref_reward": "🎉 Yangi do'stingiz sizning havolangiz orqali qo'shildi! Sizga <b>+1 ta bepul bot</b> bonusi berildi! 🎁",
        "help": (
            "❓ <b>Yordam va Buyruqlar</b>\n\n"
            "• /start — Bosh menyu\n"
            "• /new — Yangi bot yaratish\n"
            "• /mybots — Mening botlarim\n"
            "• /tariffs — Tariflar va narxlar\n"
            "• /promo — Promokod kiritish\n"
            "• /ref — Referal havola (+1 bot)\n"
            "• /admin — Admin panel (adminlar uchun)\n"
            "• /lang — Tilni o'zgartirish\n"
            "• /help — Yordam\n\n"
            "📌 <b>Qanday boshlash kerak?</b>\n"
            "1. @BotFather dan <code>/newbot</code> orqali token oling.\n"
            "2. <b>Yangi bot yaratish</b> tugmasini bosib shablon tanlang.\n"
            "3. Tokenni yuboring — botingiz darhol ishga tushadi!\n\n"
            "📩 <b>Murojaat uchun:</b> @BY_PE"
        ),
    },
    "en": {
        "welcome": (
            "✨ <b>Hello!</b>\n"
            "🚀 Welcome to <b>Soluvine Bot Builder</b>!\n\n"
            "Create your own Telegram bot in just <b>1 minute</b> without writing code:\n\n"
            "🛍 <b>Shop Bot</b> — catalog, cart, orders & /admin\n"
            "🎬 <b>Movie Bot</b> — instant movie search by code & /admin\n"
            "🎵 <b>Music Bot</b> — search/play tracks & /admin\n"
            "🤖 <b>AI Assistant</b> — Gemini AI chat & /admin\n\n"
            "💎 <i>100% free and unlimited!</i>"
        ),
        "btn_new": "✨ Create New Bot",
        "btn_list": "📋 My Bots",
        "btn_tariffs": "💎 Pricing",
        "btn_promo": "🎁 Promo Code",
        "btn_ref": "👥 Referral",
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
            "Open your bot and send <code>/admin</code> to manage it! ⚙️"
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
        "tariffs": (
            "💎 <b>Plans & Pricing</b>\n\n"
            "Your status: {status}\n\n"
            "🆓 <b>Free Plan</b>\n"
            "• Create up to 5 bots per week\n"
            "• 4 ready templates (Shop, Movie, Music, AI)\n"
            "• Earn <b>+1 free bot</b> per invited friend\n\n"
            "👑 <b>VIP (Free via Referrals / Promo)</b>\n"
            "• ♾ Unlimited bots\n"
            "• ⚙️ Admin panel (/admin)\n"
            "• ⚡ Priority speed & support"
        ),
        "limit_reached": "⚠️ <b>Weekly limit reached!</b> ({used}/{limit} bots)\n\n{tariffs}",
        "ask_promo": "🎁 Send your promo code:",
        "promo_ok": (
            "🎉 <b>Congratulations!</b>\n\n"
            "👑 Promo code activated!\n"
            "You received <b>1 month of VIP</b> (unlimited bots)! 🚀\n"
            "📅 Valid until: <code>{until}</code>"
        ),
        "promo_used": "⚠️ You have already used this promo code.",
        "promo_bad": "❌ Invalid promo code.",
        "ref_text": (
            "👥 <b>Referral Program</b>\n\n"
            "Invite friends and get <b>+1 free bot slot</b> for every new user!\n\n"
            "👤 Invited friends: <b>{refs}</b>\n"
            "🎁 Bonus bot slots: <b>{bonus}</b>\n\n"
            "🔗 Your link:\n<code>{link}</code>"
        ),
        "ref_reward": "🎉 A new friend joined via your link! You received <b>+1 free bot</b> bonus! 🎁",
        "help": (
            "❓ <b>Help & Commands</b>\n\n"
            "• /start — Main menu\n"
            "• /new — Create a new bot\n"
            "• /mybots — My bots\n"
            "• /tariffs — Plans & pricing\n"
            "• /promo — Redeem promo code\n"
            "• /ref — Referral link (+1 bot)\n"
            "• /admin — Admin panel (admins only)\n"
            "• /lang — Change language\n"
            "• /help — Help\n\n"
            "📌 <b>How to start?</b>\n"
            "1. Get a token from @BotFather using <code>/newbot</code>.\n"
            "2. Tap <b>Create New Bot</b> and pick a template.\n"
            "3. Send the token — your bot goes live immediately!\n\n"
            "📩 <b>Contact / Support:</b> @BY_PE"
        ),
    },
    "ru": {
        "welcome": (
            "✨ <b>Здравствуйте!</b>\n"
            "🚀 Добро пожаловать в <b>Soluvine Bot Builder</b>!\n\n"
            "Создайте собственного Telegram-бота за <b>1 минуту</b> без единой строчки кода:\n\n"
            "🛍 <b>Магазин-бот</b> — каталог, корзина, заказы и /admin\n"
            "🎬 <b>Кино-бот</b> — быстрый поиск фильмов по коду и /admin\n"
            "🎵 <b>Музыка-бот</b> — поиск/отправка треков и /admin\n"
            "🤖 <b>AI-помощник</b> — Gemini AI чат и /admin\n\n"
            "💎 <i>100% бесплатно и без ограничений!</i>"
        ),
        "btn_new": "✨ Создать нового бота",
        "btn_list": "📋 Мои боты",
        "btn_tariffs": "💎 Тарифы",
        "btn_promo": "🎁 Промокод",
        "btn_ref": "👥 Реферал",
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
            "Откройте бота и отправьте <code>/admin</code> для управления! ⚙️"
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
        "tariffs": (
            "💎 <b>Тарифы и цены</b>\n\n"
            "Ваш статус: {status}\n\n"
            "🆓 <b>Бесплатно</b>\n"
            "• До 5 ботов в неделю\n"
            "• 4 готовых шаблона (Магазин, Кино, Музыка, AI)\n"
            "• За каждого приглашённого друга <b>+1 бесплатный бот</b>\n\n"
            "👑 <b>VIP (бесплатно через рефералов / промокод)</b>\n"
            "• ♾ Безлимитное создание ботов\n"
            "• ⚙️ Админ-панель (/admin)\n"
            "• ⚡ Приоритетная скорость и поддержка"
        ),
        "limit_reached": "⚠️ <b>Недельный лимит исчерпан!</b> ({used}/{limit} ботов)\n\n{tariffs}",
        "ask_promo": "🎁 Отправьте ваш промокод:",
        "promo_ok": (
            "🎉 <b>Поздравляем!</b>\n\n"
            "👑 Промокод активирован!\n"
            "Вам выдан <b>VIP на 1 месяц</b> (безлимитные боты)! 🚀\n"
            "📅 Действует до: <code>{until}</code>"
        ),
        "promo_used": "⚠️ Вы уже использовали этот промокод.",
        "promo_bad": "❌ Промокод не найден.",
        "ref_text": (
            "👥 <b>Реферальная программа</b>\n\n"
            "Приглашайте друзей — за каждого нового пользователя вы получите "
            "<b>+1 бесплатного бота</b>!\n\n"
            "👤 Приглашено друзей: <b>{refs}</b>\n"
            "🎁 Бонусные боты: <b>{bonus}</b>\n\n"
            "🔗 Ваша ссылка:\n<code>{link}</code>"
        ),
        "ref_reward": "🎉 Новый друг присоединился по вашей ссылке! Вам начислен бонус <b>+1 бесплатный бот</b>! 🎁",
        "help": (
            "❓ <b>Помощь и команды</b>\n\n"
            "• /start — Главное меню\n"
            "• /new — Создать нового бота\n"
            "• /mybots — Мои боты\n"
            "• /tariffs — Тарифы и цены\n"
            "• /promo — Ввести промокод\n"
            "• /ref — Реферальная ссылка (+1 бот)\n"
            "• /admin — Админ-панель (для админов)\n"
            "• /lang — Сменить язык\n"
            "• /help — Помощь\n\n"
            "📌 <b>Как начать?</b>\n"
            "1. Получите токен у @BotFather через <code>/newbot</code>.\n"
            "2. Нажмите <b>Создать нового бота</b> и выберите шаблон.\n"
            "3. Отправьте токен — бот сразу начнёт работать!\n\n"
            "📩 <b>Для связи / Поддержка:</b> @BY_PE"
        ),
    },
}


class CreateBotState(StatesGroup):
    token = State()
    ai_key = State()


class UpdateAiKeyState(StatesGroup):
    ai_key = State()


class PromoState(StatesGroup):
    code = State()


class AdminTariffState(StatesGroup):
    user_and_tariff = State()


def _is_builder_admin(user_id: int) -> bool:
    raw = os.getenv("ADMIN_IDS", "").strip()
    if not raw:
        return False
    allowed = {int(x.strip()) for x in raw.split(",") if x.strip().isdigit()}
    return user_id in allowed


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
            [
                InlineKeyboardButton(text=t(lang, "btn_list"), callback_data="b:list"),
                InlineKeyboardButton(text=t(lang, "btn_help"), callback_data="b:help"),
            ],
            [
                InlineKeyboardButton(text=t(lang, "btn_lang"), callback_data="b:lang"),
            ],
        ]
        return InlineKeyboardMarkup(inline_keyboard=rows)

    def tariffs_kb(lang: str) -> InlineKeyboardMarkup:
        return InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text=t(lang, "btn_promo"), callback_data="b:promo"),
                    InlineKeyboardButton(text=t(lang, "btn_ref"), callback_data="b:ref"),
                ],
                [InlineKeyboardButton(text=t(lang, "btn_back"), callback_data="b:home")],
            ]
        )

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

    def _tariffs_text(lang: str, used: int, limit: int, is_vip: bool) -> str:
        if is_vip:
            status = "👑 <b>VIP (Cheksiz)</b>" if lang == "uz" else ("👑 <b>VIP (Unlimited)</b>" if lang == "en" else "👑 <b>VIP (Безлимит)</b>")
        else:
            status = f"🆓 <b>Free</b> ({used}/{limit})"
        return t(lang, "tariffs").format(status=status)

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext, bot: Bot) -> None:
        await state.clear()
        args = (message.text or "").split(maxsplit=1)
        ref_id = None
        if len(args) > 1 and args[1].startswith("ref_"):
            try:
                ref_id = int(args[1][4:])
            except ValueError:
                ref_id = None
        is_new_user, rewarded_ref = await db.ensure_user(message.from_user.id, referred_by=ref_id)
        if is_new_user:
            admin_ids_raw = os.getenv("ADMIN_IDS", "").strip()
            for aid in {int(x.strip()) for x in admin_ids_raw.split(",") if x.strip().isdigit()}:
                try:
                    await bot.send_message(
                        aid,
                        f"🔔 <b>Yangi foydalanuvchi!</b>\n"
                        f"👤 {message.from_user.full_name} (@{message.from_user.username or 'yoq'})\n"
                        f"🆔 <code>{message.from_user.id}</code>",
                    )
                except Exception:
                    pass
        if rewarded_ref:
            try:
                ref_lang = await db.get_user_lang(rewarded_ref)
                ref_total = await db.count_referrals(rewarded_ref)
                if ref_total == 5:
                    await bot.send_message(
                        rewarded_ref,
                        "🎁🎉 <b>SUPER SOVG'A!</b>\n\n"
                        "Siz <b>5 ta do'stingizni</b> taklif qildingiz!\n"
                        "Sizga avtomatik ravishda <b>1 oylik VIP</b> (cheksiz bot yaratish + admin panel) sovg'a qilindi! 👑",
                    )
                else:
                    await bot.send_message(
                        rewarded_ref,
                        t(ref_lang, "ref_reward")
                        + f"\n📊 Takliflar: <b>{ref_total}/5</b> (5 tada 1 oylik VIP sovg'a! 🎁)",
                    )
            except Exception:
                pass
        lang = await db.get_user_lang(message.from_user.id)
        await message.answer(t(lang, "welcome"), reply_markup=home_kb(lang))

    @router.message(Command("tariffs"))
    async def cmd_tariffs(message: Message) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        _, used, limit, is_vip = await db.can_create_bot(message.from_user.id)
        await message.answer(_tariffs_text(lang, used, limit, is_vip), reply_markup=tariffs_kb(lang))

    @router.callback_query(F.data == "b:tariffs")
    async def cb_tariffs(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        _, used, limit, is_vip = await db.can_create_bot(call.from_user.id)
        await call.message.edit_text(_tariffs_text(lang, used, limit, is_vip), reply_markup=tariffs_kb(lang))
        await call.answer()

    @router.message(Command("promo"))
    async def cmd_promo(message: Message, state: FSMContext) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        await state.set_state(PromoState.code)
        await message.answer(t(lang, "ask_promo"))

    @router.callback_query(F.data == "b:promo")
    async def cb_promo(call: CallbackQuery, state: FSMContext) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        await state.set_state(PromoState.code)
        await call.message.answer(t(lang, "ask_promo"))
        await call.answer()

    @router.message(PromoState.code, F.text)
    async def process_promo(message: Message, state: FSMContext) -> None:
        code = message.text.strip().upper()
        await state.clear()
        lang = await db.get_user_lang(message.from_user.id)
        ok, info = await db.redeem_promo(message.from_user.id, code, days=30)
        if ok:
            await message.answer(
                t(lang, "promo_ok").format(until=info[:10]),
                reply_markup=home_kb(lang),
            )
        elif info == "already_used":
            await message.answer(t(lang, "promo_used"), reply_markup=home_kb(lang))
        else:
            await message.answer(t(lang, "promo_bad"), reply_markup=home_kb(lang))

    async def _ref_message(user_id: int, bot: Bot) -> str:
        lang = await db.get_user_lang(user_id)
        me = await bot.get_me()
        user = await db.get_user(user_id)
        refs = await db.count_referrals(user_id)
        link = f"https://t.me/{me.username}?start=ref_{user_id}"
        return t(lang, "ref_text").format(
            refs=refs,
            bonus=user.get("bonus_bots", 0),
            link=link,
        )

    @router.message(Command("ref"))
    async def cmd_ref(message: Message, bot: Bot) -> None:
        await message.answer(await _ref_message(message.from_user.id, bot))

    @router.callback_query(F.data == "b:ref")
    async def cb_ref(call: CallbackQuery, bot: Bot) -> None:
        await call.message.answer(await _ref_message(call.from_user.id, bot))
        await call.answer()

    @router.message(Command("admin"))
    async def cmd_builder_admin(message: Message, state: FSMContext) -> None:
        if not os.getenv("ADMIN_IDS", "").strip():
            await message.answer(
                "⛔ Admin panel hali sozlanmagan.\n"
                f"Render → Environment ga <code>ADMIN_IDS={message.from_user.id}</code> qo'shing!"
            )
            return
        if not _is_builder_admin(message.from_user.id):
            await message.answer("⛔ Bu bo'lim faqat adminlar uchun.")
            return
        stats = await db.get_stats()
        users = await db.list_users(20)
        lines = [
            "👑 <b>Builder Admin Panel — Statistika</b>\n",
            f"👥 Jami foydalanuvchilar: <b>{stats['users']}</b> (bugun: +{stats['users_today']})",
            f"🤖 Jami botlar: <b>{stats['bots']}</b>\n",
            "<b>📊 Shablonlar bo'yicha:</b>",
            f"• 🛍 Savdo bot: <b>{stats['shop']}</b>",
            f"• 🎬 Kino bot: <b>{stats['movie']}</b>",
            f"• 🎵 Musiqa bot: <b>{stats['music']}</b>",
            f"• 🤖 AI bot: <b>{stats['ai']}</b>\n",
            "<b>So'nggi foydalanuvchilar:</b>",
        ]
        for u in users:
            t_badge = "👑 VIP" if u.get("tariff") == "vip" else "🆓 Free"
            lines.append(
                f"• <code>{u['user_id']}</code> — {t_badge} (bonus: {u.get('bonus_bots', 0)})"
            )
        lines.append(
            "\nTarifni o'zgartirish uchun: <code>ID vip</code> yoki <code>ID free</code> yozib yuboring.\n"
            "<i>(Bekor qilish uchun /start)</i>"
        )
        await state.set_state(AdminTariffState.user_and_tariff)
        await message.answer("\n".join(lines))

    @router.message(AdminTariffState.user_and_tariff, F.text)
    async def admin_set_tariff(message: Message, state: FSMContext) -> None:
        if not _is_builder_admin(message.from_user.id):
            await state.clear()
            return
        parts = message.text.strip().split()
        if len(parts) != 2 or not parts[0].isdigit() or parts[1].lower() not in ("vip", "free"):
            await message.answer(
                "Format: <code>123456789 vip</code> yoki <code>123456789 free</code> (yoki /start)."
            )
            return
        uid = int(parts[0])
        tariff = parts[1].lower()
        await db.set_user_tariff(uid, tariff)
        await state.clear()
        await message.answer(
            f"✅ Foydalanuvchi <code>{uid}</code> tarifi <b>{tariff.upper()}</b> ga o'zgartirildi!"
        )

    @router.message(Command("new"))
    async def cmd_new(message: Message, state: FSMContext) -> None:
        await state.clear()
        lang = await db.get_user_lang(message.from_user.id)
        allowed, used, limit, is_vip = await db.can_create_bot(message.from_user.id)
        if not allowed:
            await message.answer(
                t(lang, "limit_reached").format(
                    used=used,
                    limit=limit,
                    tariffs=_tariffs_text(lang, used, limit, is_vip),
                ),
                reply_markup=tariffs_kb(lang),
            )
            return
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

    @router.callback_query(F.data == "b:rate")
    async def cb_rate(call: CallbackQuery) -> None:
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="⭐1", callback_data="b:rated:1"),
                    InlineKeyboardButton(text="⭐2", callback_data="b:rated:2"),
                    InlineKeyboardButton(text="⭐3", callback_data="b:rated:3"),
                    InlineKeyboardButton(text="⭐4", callback_data="b:rated:4"),
                    InlineKeyboardButton(text="⭐5", callback_data="b:rated:5"),
                ],
                [InlineKeyboardButton(text="⬅️", callback_data="b:home")],
            ]
        )
        await call.message.edit_text("⭐ <b>Botimizni necha yulduzga baholaysiz?</b>", reply_markup=kb)
        await call.answer()

    @router.callback_query(F.data.startswith("b:rated:"))
    async def cb_rated(call: CallbackQuery, bot: Bot) -> None:
        stars = int(call.data.split(":")[2])
        admin_ids_raw = os.getenv("ADMIN_IDS", "").strip()
        for aid in {int(x.strip()) for x in admin_ids_raw.split(",") if x.strip().isdigit()}:
            try:
                await bot.send_message(
                    aid,
                    f"⭐ <b>Yangi baho: {'⭐' * stars} ({stars}/5)</b>\n"
                    f"👤 {call.from_user.full_name} (<code>{call.from_user.id}</code>)",
                )
            except Exception:
                pass
        lang = await db.get_user_lang(call.from_user.id)
        await call.answer(f"Rahmat! {'⭐' * stars}", show_alert=True)
        await call.message.edit_text(t(lang, "welcome"), reply_markup=home_kb(lang))

    @router.callback_query(F.data == "b:help")
    async def cb_help(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        await call.message.edit_text(t(lang, "help"), reply_markup=home_kb(lang))
        await call.answer()

    @router.callback_query(F.data == "b:new")
    async def cb_new(call: CallbackQuery) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        allowed, used, limit, is_vip = await db.can_create_bot(call.from_user.id)
        if not allowed:
            await call.message.edit_text(
                t(lang, "limit_reached").format(
                    used=used,
                    limit=limit,
                    tariffs=_tariffs_text(lang, used, limit, is_vip),
                ),
                reply_markup=tariffs_kb(lang),
            )
            await call.answer()
            return
        await call.message.edit_text(t(lang, "choose_type"), reply_markup=types_kb(lang))
        await call.answer()

    TYPE_DESCRIPTIONS = {
        "shop": (
            "<blockquote>"
            "• Mahsulot katalogi, narx va rasmlar\n"
            "• Savatcha va tezkor buyurtma qabul qilish\n"
            "• Admin panel (/admin) — qo'shish va o'chirish"
            "</blockquote>\n\n"
            "<i>Mahsulotlarni o'zingiz qo'shasiz: /admin orqali.</i>"
        ),
        "movie": (
            "<blockquote>"
            "• Kino kodini yuborgan foydalanuvchiga kino darhol boradi\n"
            "• Video va fayl (.mkv / .mp4) ko'rinishidagi kinolar\n"
            "• Nom bo'yicha qidirish, top va yangi kinolar\n"
            "• Admin panel (/admin) — qulay boshqaruv"
            "</blockquote>\n\n"
            "<i>Kinolarni o'zingiz qo'shasiz: botga video yoki fayl yuborsangiz kifoya.</i>"
        ),
        "music": (
            "<blockquote>"
            "• Qo'shiq nomi yoki ijrochi bo'yicha tezkor qidiruv\n"
            "• Zamonaviy Music Mini App pleyeri\n"
            "• Guruhga qo'shish va ulashish tugmalari\n"
            "• Admin panel (/admin) — MP3 qo'shish"
            "</blockquote>\n\n"
            "<i>Qo'shiqlarni o'zingiz qo'shasiz: MP3 yuborsangiz kifoya.</i>"
        ),
        "ai": (
            "<blockquote>"
            "• Gemini sun'iy intellekt bilan tezkor suhbat\n"
            "• Kod, tarjima, g'oya va savollarga javob\n"
            "• O'z API kalitingizni ulash imkoniyati"
            "</blockquote>\n\n"
            "<i>Botingiz tayyor holda darhol ishga tushadi.</i>"
        ),
    }

    @router.callback_query(F.data.startswith("b:type:"))
    async def cb_choose_type(call: CallbackQuery, state: FSMContext) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        allowed, used, limit, is_vip = await db.can_create_bot(call.from_user.id)
        if not allowed:
            await call.message.edit_text(
                t(lang, "limit_reached").format(
                    used=used,
                    limit=limit,
                    tariffs=_tariffs_text(lang, used, limit, is_vip),
                ),
                reply_markup=tariffs_kb(lang),
            )
            await call.answer()
            return
        bot_type = call.data.split(":")[2]
        await state.update_data(bot_type=bot_type)
        desc = TYPE_DESCRIPTIONS.get(bot_type, "")
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🔑 Token orqali ulash", callback_data=f"b:tokenmode:{bot_type}")],
                [InlineKeyboardButton(text="⬅️ Boshqa tur", callback_data="b:new")],
            ]
        )
        await call.message.edit_text(
            f"<b>{type_label(lang, bot_type)}</b>\n\n"
            f"{desc}\n\n"
            "👇 Tayyor tokeningizni ulash uchun tugmani bosing.",
            reply_markup=kb,
        )
        await call.answer()

    @router.callback_query(F.data.startswith("b:tokenmode:"))
    async def cb_token_mode(call: CallbackQuery, state: FSMContext) -> None:
        lang = await db.get_user_lang(call.from_user.id)
        bot_type = call.data.split(":")[2]
        await state.update_data(bot_type=bot_type)
        await state.set_state(CreateBotState.token)
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🤖 @BotFather ni ochish", url="https://t.me/BotFather")],
                [InlineKeyboardButton(text="⬅️ Boshqa tur", callback_data="b:new")],
            ]
        )
        await call.message.edit_text(
            t(lang, "ask_token").format(label=type_label(lang, bot_type)),
            reply_markup=kb,
        )
        await call.answer()

    @router.message(CreateBotState.token, F.text)
    async def receive_token(message: Message, state: FSMContext) -> None:
        lang = await db.get_user_lang(message.from_user.id)
        allowed, used, limit, is_vip = await db.can_create_bot(message.from_user.id)
        if not allowed:
            await state.clear()
            await message.answer(
                t(lang, "limit_reached").format(
                    used=used,
                    limit=limit,
                    tariffs=_tariffs_text(lang, used, limit, is_vip),
                ),
                reply_markup=tariffs_kb(lang),
            )
            return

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
        allowed, used, limit, is_vip = await db.can_create_bot(message.from_user.id)
        if not allowed:
            await state.clear()
            await message.answer(
                t(lang, "limit_reached").format(
                    used=used,
                    limit=limit,
                    tariffs=_tariffs_text(lang, used, limit, is_vip),
                ),
                reply_markup=tariffs_kb(lang),
            )
            return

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
