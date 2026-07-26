from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from config import config
from database.crud import get_or_create_user, get_system_stats
from database.database import AsyncSessionLocal
from keyboards.inline import admin_panel_keyboard, back_keyboard

router = Router()

def is_admin_check(telegram_id: int) -> bool:
    return telegram_id in config.ADMIN_IDS

@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if not is_admin_check(message.from_user.id):
        await message.answer("⚠️ ليس لديك صلاحيات الوصول للوحة التحكم.")
        return

    await state.clear()
    async with AsyncSessionLocal() as session:
        stats = await get_system_stats(session)

    text = (
        f"⚙️ <b>لوحة تحكم الأدمن الرئيسية</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>إجمالي المستخدمين:</b> {stats['users_count']}\n"
        f"💰 <b>إجمالي الإيرادات:</b> ${stats['total_revenue']:.2f}\n"
        f"📥 <b>إيداعات معلقة:</b> {stats['pending_deposits_count']}\n"
        f"🛍️ <b>طلبات شراء معلقة:</b> {stats['pending_orders_count']}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"اختر من القائمة أدناه لإدارة النظام:"
    )

    await message.answer(text=text, reply_markup=admin_panel_keyboard(), parse_mode="HTML")


@router.callback_query(F.data == "admin_dashboard")
async def cb_admin_dashboard(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        await callback.answer("⚠️ غير مصرح لك!", show_alert=True)
        return

    await state.clear()
    async with AsyncSessionLocal() as session:
        stats = await get_system_stats(session)

    text = (
        f"⚙️ <b>لوحة تحكم الأدمن الرئيسية</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>إجمالي المستخدمين:</b> {stats['users_count']}\n"
        f"💰 <b>إجمالي الإيرادات:</b> ${stats['total_revenue']:.2f}\n"
        f"📥 <b>إيداعات معلقة:</b> {stats['pending_deposits_count']}\n"
        f"🛍️ <b>طلبات شراء معلقة:</b> {stats['pending_orders_count']}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"اختر من القائمة أدناه لإدارة النظام:"
    )

    await callback.message.edit_text(text=text, reply_markup=admin_panel_keyboard(), parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data == "admin_stats")
async def cb_admin_stats(callback: CallbackQuery):
    if not is_admin_check(callback.from_user.id):
        return

    async with AsyncSessionLocal() as session:
        stats = await get_system_stats(session)

    text = (
        f"📊 <b>إحصائيات النظام الشاملة</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"👥 <b>عدد الأعضاء المسجلين:</b> {stats['users_count']}\n"
        f"💵 <b>إجمالي المشتريات (المبيعات):</b> ${stats['total_revenue']:.2f}\n"
        f"📥 <b>طلبات الإيداع بانتظار المراجعة:</b> {stats['pending_deposits_count']}\n"
        f"🛍️ <b>طلبات الشحن بانتظار التنفيذ:</b> {stats['pending_orders_count']}\n"
        f"━━━━━━━━━━━━━━━━━━"
    )

    await callback.message.edit_text(text=text, reply_markup=back_keyboard("admin_dashboard"), parse_mode="HTML")
    await callback.answer()
