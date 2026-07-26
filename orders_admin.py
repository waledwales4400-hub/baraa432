from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from config import config
from database.crud import (
    get_pending_orders,
    update_order_status,
    get_user_by_id
)
from database.database import AsyncSessionLocal
from keyboards.inline import admin_order_action_keyboard, back_keyboard
from states.fsm import AdminStates

router = Router()

def is_admin_check(telegram_id: int) -> bool:
    return telegram_id in config.ADMIN_IDS

@router.callback_query(F.data == "admin_pending_orders")
async def cb_admin_pending_orders(callback: CallbackQuery):
    if not is_admin_check(callback.from_user.id):
        return

    async with AsyncSessionLocal() as session:
        orders = await get_pending_orders(session)

    if not orders:
        text = "🛍️ <b>لا توجد طلبات شراء معلقة حالياً.</b>"
        await callback.message.edit_text(text=text, reply_markup=back_keyboard("admin_dashboard"), parse_mode="HTML")
        await callback.answer()
        return

    await callback.message.answer(
        f"🛍️ <b>قائمة طلبات الشراء المعلقة ({len(orders)} طلبات):</b>",
        parse_mode="HTML"
    )

    async with AsyncSessionLocal() as session:
        for ord_item in orders:
            user = await get_user_by_id(session, ord_item.user_id)
            user_name = user.full_name if user else "غير معروف"
            user_tg_id = user.telegram_id if user else 0

            text = (
                f"🛍️ <b>طلب شراء رقم #{ord_item.id}</b>\n"
                f"👤 <b>المستفيد:</b> {user_name}\n"
                f"🆔 <b>User ID:</b> <code>{user_tg_id}</code>\n"
                f"🎮 <b>المنتج:</b> {ord_item.product_name}\n"
                f"💰 <b>السعر:</b> ${ord_item.price:.2f}\n"
                f"📌 <b>بيانات اللاعب:</b> <code>{ord_item.player_info}</code>\n"
                f"📅 <b>التاريخ:</b> {ord_item.created_at.strftime('%Y-%m-%d %H:%M')}"
            )

            kb = admin_order_action_keyboard(ord_item.id)
            await callback.message.answer(text=text, reply_markup=kb, parse_mode="HTML")

    await callback.answer()


@router.callback_query(F.data.startswith("admin_ord_complete_"))
async def cb_start_complete_order(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        return

    order_id = int(callback.data.split("_")[-1])
    await state.update_data(complete_order_id=order_id)
    await state.set_state(AdminStates.waiting_for_order_delivery_code)

    await callback.message.answer(
        f"✅ <b>تأكيد إكمال الطلب #{order_id}:</b>\n\n"
        f"أدخل كود الشحن / رسالة التأكيد أو تفاصيل التسليم للمستخدم (أو اكتب 'تم الشحن بنجاح'):",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminStates.waiting_for_order_delivery_code)
async def process_order_completion(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_check(message.from_user.id):
        return

    delivery_code = message.text.strip() if message.text else "تم الشحن بنجاح إلى حسابك."
    data = await state.get_data()
    order_id = data.get("complete_order_id")

    async with AsyncSessionLocal() as session:
        try:
            order = await update_order_status(
                session=session,
                order_id=order_id,
                status="completed",
                delivery_code=delivery_code
            )
            user = await get_user_by_id(session, order.user_id)
        except ValueError as e:
            await message.answer(f"⚠️ {e}")
            await state.clear()
            return

    await state.clear()
    await message.answer(f"✅ تم إكمال الطلب #{order_id} وإرسال البيانات للعميل.")

    # Notify User
    if user:
        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    f"🎉 <b>تم إكمال طلبك بنجاح!</b>\n\n"
                    f"📦 <b>رقم الطلب:</b> #{order.id}\n"
                    f"🎮 <b>المنتج:</b> {order.product_name}\n"
                    f"🎁 <b>بيانات الشحن / الكود:</b>\n"
                    f"<code>{delivery_code}</code>\n\n"
                    f"شكراً لثقتك بنا! نتمنى لك تجربة ممتعة 🎮"
                ),
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Failed to notify user {user.telegram_id}: {e}")


@router.callback_query(F.data.startswith("admin_ord_reject_"))
async def cb_start_reject_order(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        return

    order_id = int(callback.data.split("_")[-1])
    await state.update_data(reject_order_id=order_id)
    await state.set_state(AdminStates.waiting_for_order_rejection_reason)

    await callback.message.answer(
        f"❌ <b>الرفض وإعادة الرصيد للطلب #{order_id}:</b>\n\n"
        f"اكتب سبب الرفض الموضح للعميل:",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminStates.waiting_for_order_rejection_reason)
async def process_order_rejection(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_check(message.from_user.id):
        return

    reason = message.text.strip() if message.text else "البيانات غير صحيحة أو السيرفر غير متوفر"
    data = await state.get_data()
    order_id = data.get("reject_order_id")

    async with AsyncSessionLocal() as session:
        try:
            order = await update_order_status(
                session=session,
                order_id=order_id,
                status="rejected",
                delivery_code=f"سبب الرفض: {reason}"
            )
            user = await get_user_by_id(session, order.user_id)
        except ValueError as e:
            await message.answer(f"⚠️ {e}")
            await state.clear()
            return

    await state.clear()
    await message.answer(f"❌ تم رفض الطلب #{order_id} وإعادة المبلغ (${order.price:.2f}) لمحفظة العميل.")

    # Notify User
    if user:
        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    f"❌ <b>تم رفض طلب الشراء رقم #{order.id}</b>\n\n"
                    f"🎮 <b>المنتج:</b> {order.product_name}\n"
                    f"📝 <b>سبب الرفض:</b> {reason}\n"
                    f"🔄 <b>تمت إعادة مبلغ ${order.price:.2f} إلى محفظتك تلقائياً!</b>\n"
                    f"💰 <b>رصيدك الحالي:</b> ${user.balance:.2f}"
                ),
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Failed to notify user {user.telegram_id}: {e}")
