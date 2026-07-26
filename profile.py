from aiogram import Router, F
from aiogram.types import CallbackQuery
from database.crud import get_or_create_user
from database.database import AsyncSessionLocal
from keyboards.inline import back_keyboard

router = Router()

@router.callback_query(F.data == "menu_profile")
async def cb_profile(callback: CallbackQuery):
    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(
            session=session,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name or "مستخدم"
        )

    reg_date = user.created_at.strftime("%Y-%m-%d")
    username_str = f"@{user.username}" if user.username else "غير محدد"

    text = (
        f"👤 <b>معلومات حسابك الشخصي</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🆔 <b>معرف التليجرام:</b> <code>{user.telegram_id}</code>\n"
        f"👤 <b>الاسم:</b> {user.full_name}\n"
        f"🏷️ <b>اسم المستخدم:</b> {username_str}\n"
        f"📅 <b>تاريخ التسجيل:</b> {reg_date}\n\n"
        f"💰 <b>الرصيد الحالي:</b> <code>${user.balance:.2f}</code>\n"
        f"💸 <b>الرصيد المستهلك:</b> <code>${user.total_spent:.2f}</code>\n"
        f"📦 <b>إجمالي الطلبات:</b> {user.orders_count}\n"
        f"🎖️ <b>المستوى / الرتبة:</b> {user.rank}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💡 <i>تترقى رتبتك تلقائياً كلما زادت مشترياتك في المتجر!</i>"
    )

    await callback.message.edit_text(
        text=text,
        reply_markup=back_keyboard("menu_main"),
        parse_mode="HTML"
    )
    await callback.answer()
