from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from config import config
from database.crud import (
    get_pending_deposits,
    approve_deposit,
    reject_deposit,
    get_user_by_id
)
from database.database import AsyncSessionLocal
from keyboards.inline import admin_deposit_action_keyboard, back_keyboard
from states.fsm import AdminStates

router = Router()

def is_admin_check(telegram_id: int) -> bool:
    return telegram_id in config.ADMIN_IDS

@router.callback_query(F.data == "admin_pending_deposits")
async def cb_admin_pending_deposits(callback: CallbackQuery):
    if not is_admin_check(callback.from_user.id):
        return

    async with AsyncSessionLocal() as session:
        deposits = await get_pending_deposits(session)

    if not deposits:
        text = "📥 <b>لا توجد طلبات إيداع معلقة حالياً.</b>"
        await callback.message.edit_text(text=text, reply_markup=back_keyboard("admin_dashboard"), parse_mode="HTML")
        await callback.answer()
        return

    await callback.message.answer(
        f"📥 <b>قائمة طلبات الإيداع المعلقة ({len(deposits)} طلبات):</b>",
        parse_mode="HTML"
    )

    async with AsyncSessionLocal() as session:
        for dep in deposits:
            user = await get_user_by_id(session, dep.user_id)
            user_name = user.full_name if user else "غير معروف"
            user_tg_id = user.telegram_id if user else 0

            text = (
                f"📥 <b>طلب إيداع رقم #{dep.id}</b>\n"
                f"👤 <b>المستخدم:</b> {user_name}\n"
                f"🆔 <b>ID:</b> <code>{user_tg_id}</code>\n"
                f"💳 <b>الطريقة:</b> {dep.method}\n"
                f"💰 <b>المبلغ:</b> {dep.amount} {dep.currency}\n"
                f"📝 <b>التفاصيل:</b> {dep.details or 'لا يوجد'}\n"
                f"📅 <b>التاريخ:</b> {dep.created_at.strftime('%Y-%m-%d %H:%M')}"
            )

            kb = admin_deposit_action_keyboard(dep.id)
            if dep.receipt_photo_id:
                try:
                    await callback.message.answer_photo(
                        photo=dep.receipt_photo_id,
                        caption=text,
                        reply_markup=kb,
                        parse_mode="HTML"
                    )
                except Exception:
                    await callback.message.answer(text=text, reply_markup=kb, parse_mode="HTML")
            else:
                await callback.message.answer(text=text, reply_markup=kb, parse_mode="HTML")

    await callback.answer()


@router.callback_query(F.data.startswith("admin_dep_approve_"))
async def cb_approve_deposit(callback: CallbackQuery, bot: Bot):
    if not is_admin_check(callback.from_user.id):
        return

    deposit_id = int(callback.data.split("_")[-1])

    async with AsyncSessionLocal() as session:
        try:
            deposit = await approve_deposit(session, deposit_id, admin_notes="تم القبول بواسطة الأدمن")
            user = await get_user_by_id(session, deposit.user_id)
        except ValueError as e:
            await callback.answer(f"⚠️ {e}", show_alert=True)
            return

    await callback.answer("✅ تم قبول الإيداع وإضافة الرصيد للمستخدم!", show_alert=True)
    
    # Update admin message
    try:
        await callback.message.edit_caption(
            caption=(callback.message.caption or "") + "\n\n✅ <b>حالة الطلب: مقبول وتم إضافة الرصيد.</b>",
            reply_markup=None,
            parse_mode="HTML"
        )
    except Exception:
        try:
            await callback.message.edit_text(
                text=(callback.message.text or "") + "\n\n✅ <b>حالة الطلب: مقبول وتم إضافة الرصيد.</b>",
                reply_markup=None,
                parse_mode="HTML"
            )
        except Exception:
            pass

    # Notify user
    if user:
        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    f"🎉 <b>تمت الموافقة على طلب الإيداع #{deposit.id}!</b>\n\n"
                    f"💵 <b>المبلغ المضاف:</b> ${deposit.amount:.2f}\n"
                    f"💰 <b>رصيدك الجديد:</b> ${user.balance:.2f}\n\n"
                    f"شكراً لاستخدامك متجرنا! 🛒"
                ),
                parse_mode="HTML"
            )
        except Exception as e:
            print(f"Failed to notify user {user.telegram_id}: {e}")


@router.callback_query(F.data.startswith("admin_dep_reject_"))
async def cb_start_reject_deposit(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        return

    deposit_id = int(callback.data.split("_")[-1])
    await state.update_data(reject_deposit_id=deposit_id)
    await state.set_state(AdminStates.waiting_for_deposit_rejection_reason)

    await callback.message.answer(
        f"❌ <b>يرجى كتابة سبب رفض طلب الإيداع #{deposit_id}:</b>",
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(AdminStates.waiting_for_deposit_rejection_reason)
async def process_deposit_rejection(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_check(message.from_user.id):
        return

    reason = message.text.strip() if message.text else "عدم تطابق بيانات الدفع"
    data = await state.get_data()
    deposit_id = data.get("reject_deposit_id")

    async with AsyncSessionLocal() as session:
        try:
            deposit = await reject_deposit(session, deposit_id, admin_notes=reason)
            user = await get_user_by_id(session, deposit.user_id)
        except ValueError as e:
            await message.answer(f"⚠️ {e}")
            await state.clear()
            return

    await state.clear()
    await message.answer(f"❌ تم رفض الإيداع #{deposit_id} وإشعار المستخدم بالسبب.")

    # Notify user
    if user:
        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    f"❌ <b>للأسف، تم رفض طلب الإيداع رقم #{deposit.id}!</b>\n\n"
                    f"📝 <b>سبب الرفض:</b> {reason}\n\n"
                    f"إذا كان لديك أي استفسار يرجى التواصل مع الدعم الفني."
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass
