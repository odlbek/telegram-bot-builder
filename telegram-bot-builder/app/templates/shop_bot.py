from aiogram import Bot, Dispatcher, F, Router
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


class AddProductState(StatesGroup):
    name = State()
    price = State()
    description = State()
    photo = State()


class OrderState(StatesGroup):
    contact = State()


def build_shop_dispatcher(bot_record: dict, db: Database) -> Dispatcher:
    bot_id = bot_record["id"]
    owner_id = bot_record["owner_id"]
    title = bot_record["title"]

    dp = Dispatcher()
    router = Router()

    def main_kb(is_owner: bool) -> InlineKeyboardMarkup:
        rows = [
            [InlineKeyboardButton(text="🛍 Katalog", callback_data="shop:catalog")],
            [InlineKeyboardButton(text="🛒 Savatcha", callback_data="shop:cart")],
        ]
        if is_owner:
            rows.append(
                [InlineKeyboardButton(text="➕ Mahsulot qo'shish", callback_data="shop:add")]
            )
        return InlineKeyboardMarkup(inline_keyboard=rows)

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        is_owner = message.from_user.id == owner_id
        await message.answer(
            f"✨ <b>Assalomu alaykum!</b>\n"
            f"🛍 <b>{title}</b> rasmiy do'koniga xush kelibsiz!\n\n"
            f"📦 Mahsulotlarni ko'rish uchun <b>Katalog</b>ni bosing\n"
            f"🛒 Buyurtma berish uchun <b>Savatcha</b>ga o'ting\n\n"
            f"👇 Kerakli bo'limni tanlang:",
            reply_markup=main_kb(is_owner),
        )

    @router.message(Command("admin"))
    async def cmd_admin(message: Message) -> None:
        if message.from_user.id != owner_id:
            await message.answer("Bu bo'lim faqat bot egasi uchun.")
            return
        await message.answer(
            "⚙️ <b>Admin panel</b>\nMahsulot qo'shish uchun tugmani bosing.",
            reply_markup=main_kb(True),
        )

    @router.callback_query(F.data == "shop:catalog")
    async def show_catalog(call: CallbackQuery) -> None:
        products = await db.list_products(bot_id)
        if not products:
            await call.message.answer("Hozircha mahsulotlar yo'q.")
            await call.answer()
            return
        for p in products:
            kb_rows = [
                [
                    InlineKeyboardButton(
                        text="➕ Savatchaga", callback_data=f"shop:buy:{p['id']}"
                    )
                ]
            ]
            if call.from_user.id == owner_id:
                kb_rows.append(
                    [
                        InlineKeyboardButton(
                            text="🗑 O'chirish", callback_data=f"shop:del:{p['id']}"
                        )
                    ]
                )
            text = (
                f"<b>{p['name']}</b>\n"
                f"💰 Narxi: {p['price']:,} so'm\n"
                f"{p['description'] or ''}"
            )
            kb = InlineKeyboardMarkup(inline_keyboard=kb_rows)
            if p.get("photo_file_id"):
                await call.message.answer_photo(
                    p["photo_file_id"], caption=text, reply_markup=kb
                )
            else:
                await call.message.answer(text, reply_markup=kb)
        await call.answer()

    @router.callback_query(F.data.startswith("shop:buy:"))
    async def add_to_cart(call: CallbackQuery) -> None:
        product_id = int(call.data.split(":")[2])
        await db.add_to_cart(bot_id, call.from_user.id, product_id)
        await call.answer("Savatchaga qo'shildi ✅", show_alert=False)

    @router.callback_query(F.data.startswith("shop:del:"))
    async def delete_product(call: CallbackQuery) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        product_id = int(call.data.split(":")[2])
        await db.delete_product(bot_id, product_id)
        await call.message.delete()
        await call.answer("O'chirildi 🗑")

    @router.callback_query(F.data == "shop:cart")
    async def show_cart(call: CallbackQuery) -> None:
        items = await db.get_cart(bot_id, call.from_user.id)
        if not items:
            await call.message.answer("Savatchangiz bo'sh.")
            await call.answer()
            return
        total = 0
        lines = ["🛒 <b>Savatchangiz:</b>\n"]
        for item in items:
            sub = item["qty"] * item["price"]
            total += sub
            lines.append(f"• {item['name']} × {item['qty']} = {sub:,} so'm")
        lines.append(f"\n<b>Jami: {total:,} so'm</b>")
        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="✅ Buyurtma berish", callback_data="shop:order")],
                [InlineKeyboardButton(text="🧹 Tozalash", callback_data="shop:clear")],
            ]
        )
        await call.message.answer("\n".join(lines), reply_markup=kb)
        await call.answer()

    @router.callback_query(F.data == "shop:clear")
    async def clear_cart(call: CallbackQuery) -> None:
        await db.clear_cart(bot_id, call.from_user.id)
        await call.message.answer("Savatcha tozalandi.")
        await call.answer()

    @router.callback_query(F.data == "shop:order")
    async def start_order(call: CallbackQuery, state: FSMContext) -> None:
        await state.set_state(OrderState.contact)
        await call.message.answer(
            "📞 Buyurtmani tasdiqlash uchun telefon raqamingiz va manzilingizni yozing:"
        )
        await call.answer()

    @router.message(OrderState.contact)
    async def finish_order(message: Message, state: FSMContext, bot: Bot) -> None:
        items = await db.get_cart(bot_id, message.from_user.id)
        if not items:
            await state.clear()
            await message.answer("Savatchangiz bo'sh.")
            return
        total = sum(i["qty"] * i["price"] for i in items)
        lines = [
            f"🆕 <b>Yangi buyurtma!</b> ({title})",
            f"👤 Xaridor: {message.from_user.full_name} (@{message.from_user.username or 'yoq'})",
            f"📞 Aloqa: {message.text}",
            "\n<b>Mahsulotlar:</b>",
        ]
        for i in items:
            lines.append(f"• {i['name']} × {i['qty']} = {i['qty'] * i['price']:,} so'm")
        lines.append(f"\n<b>Jami: {total:,} so'm</b>")

        try:
            await bot.send_message(owner_id, "\n".join(lines))
        except Exception:
            pass

        await db.clear_cart(bot_id, message.from_user.id)
        await state.clear()
        await message.answer("✅ Buyurtmangiz qabul qilindi! Tez orada bog'lanamiz.")

    # ---------- ADMIN: ADD PRODUCT ----------
    @router.callback_query(F.data == "shop:add")
    async def add_start(call: CallbackQuery, state: FSMContext) -> None:
        if call.from_user.id != owner_id:
            await call.answer("Ruxsat yo'q", show_alert=True)
            return
        await state.set_state(AddProductState.name)
        await call.message.answer("Mahsulot nomini yuboring:")
        await call.answer()

    @router.message(AddProductState.name)
    async def add_name(message: Message, state: FSMContext) -> None:
        await state.update_data(name=message.text.strip())
        await state.set_state(AddProductState.price)
        await message.answer("Narxini faqat raqamda yuboring (so'm):")

    @router.message(AddProductState.price)
    async def add_price(message: Message, state: FSMContext) -> None:
        digits = "".join(ch for ch in (message.text or "") if ch.isdigit())
        if not digits:
            await message.answer("Iltimos, narxni faqat raqamda yozing:")
            return
        await state.update_data(price=int(digits))
        await state.set_state(AddProductState.description)
        await message.answer("Qisqacha tavsif yuboring (yoki `-` yozing):")

    @router.message(AddProductState.description)
    async def add_desc(message: Message, state: FSMContext) -> None:
        desc = "" if (message.text or "").strip() == "-" else (message.text or "").strip()
        await state.update_data(description=desc)
        await state.set_state(AddProductState.photo)
        await message.answer("Rasm yuboring (yoki o'tkazib yuborish uchun `-` yozing):")

    @router.message(AddProductState.photo)
    async def add_photo(message: Message, state: FSMContext) -> None:
        photo_id = message.photo[-1].file_id if message.photo else None
        data = await state.get_data()
        await db.add_product(
            bot_id=bot_id,
            name=data["name"],
            price=data["price"],
            description=data["description"],
            photo_file_id=photo_id,
        )
        await state.clear()
        await message.answer(
            "✅ Mahsulot qo'shildi!",
            reply_markup=main_kb(True),
        )

    dp.include_router(router)
    return dp
