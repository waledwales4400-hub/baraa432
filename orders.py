from aiogram import Router, F
from aiogram.types import CallbackQuery
from database.crud import get_or_create_user, get_user_orders
from database.database import AsyncSessionLocal
from keyboards.inline import back_keyboard
from services.orders import format_order_details

router = Router()

@router.callback_query(F.data == "menu_orders")
async def cb_user_orders(callback: CallbackQuery):
    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(
            session=session,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name or "مستخدم"
        )
        orders = await get_user_orders(session, user.id, limit=10)

    if not orders:
        text = (
            "📦 <b>سجل طلباتك</b>\n\n"
            "نظيرك خالٍ من الطلبات حتى الآن! يمكنك تصفح المتجر وشحن ألعابك المفضلة."
        )
        await callback.message.edit_text(text=text, reply_markup=back_keyboard("menu_main"), parse_mode="HTML")
        await callback.answer()
        return

    text = f"📦 <b>سجل أحدث طلباتك ({len(orders)} طلبات):</b>\n━━━━━━━━━━━━━━━━━━\n\n"
    for order in orders:
        text += format_order_details(order) + "\n━━━━━━━━━━━━━━━━━━\n"

    await callback.message.edit_text(text=text, reply_markup=back_keyboard("menu_main"), parse_mode="HTML")
    await callback.answer()
