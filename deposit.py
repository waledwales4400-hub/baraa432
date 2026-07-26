from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from database.crud import get_or_create_user, create_deposit
from database.database import AsyncSessionLocal
from keyboards.inline import (
    deposit_methods_keyboard,
    sham_cash_currencies_keyboard,
    back_keyboard,
    admin_deposit_action_keyboard
)
from states.fsm import DepositStates
from services.payments import get_payment_instructions
from config import config

router = Router()

@router.callback_query(F.data == "menu_deposit")
async def cb_deposit_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    text = (
        "💰 <b>قسم إيداع الرصيد</b>\n\n"
        "اختر طريقة الدفع المناسبة لك لشحن محفظتك بالمتجر:"
    )
    await callback.message.edit_text(
        text=text,
        reply_markup=deposit_methods_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "deposit_method_sham")
async def cb_deposit_sham(callback: CallbackQuery):
    text = (
        "💵 <b>إيداع عبر شام كاش</b>\n\n"
        "الرجاء اختيار العملة المراد التحويل بها:"
    )
    await callback.message.edit_text(
        text=text,
        reply_markup=sham_cash_currencies_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.in_(["deposit_sham_usd", "deposit_sham_syp", "deposit_method_syriatel"]))
async def cb_start_deposit_flow(callback: CallbackQuery, state: FSMContext):
    method = callback.data
    await state.update_data(deposit_method=method)

    instructions = get_payment_instructions(
        "sham_cash_usd" if method == "deposit_sham_usd" else (
            "sham_cash_syp" if method == "deposit_sham_syp" else "syriatel_cash"
        )
    )

    currency_label = "بالدولار ($)" if method == "deposit_sham_usd" else "بالليرة السورية (SYP)"
    prompt = (
        f"{instructions}\n\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🔢 <b>الرجاء كتابة المبلغ الذي قمت بتحويله {currency_label}:</b>"
    )

    await state.set_state(DepositStates.waiting_for_amount)
    await callback.message.edit_text(
        text=prompt,
        reply_markup=back_keyboard("menu_deposit"),
        parse_mode="HTML"
    )
    await callback.answer()


@router.message(DepositStates.waiting_for_amount)
async def process_deposit_amount(message: Message, state: FSMContext):
    text_val = message.text.strip() if message.text else ""
    try:
        amount = float(text_val)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("⚠️ الرجاء أدخال رقم مبلغ صحيح وموجب (مثال: 10 أو 10000):")
        return

    await state.update_data(deposit_amount=amount)
    data = await state.get_data()
    method = data.get("deposit_method")

    await state.set_state(DepositStates.waiting_for_receipt)

    prompt = (
        f"✅ تم تسجيل المبلغ: <b>{amount}</b>\n\n"
        f"📸 <b>الان يرجى إرسال صورة إيصال التحويل (أو كود العملية / رقم المحفظة المحولة منه في رسالة):</b>"
    )
    await message.answer(text=prompt, reply_markup=back_keyboard("menu_deposit"), parse_mode="HTML")


@router.message(DepositStates.waiting_for_receipt)
async def process_deposit_receipt(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    method = data.get("deposit_method")
    amount = data.get("deposit_amount")

    receipt_photo_id = None
    details = None

    if message.photo:
        receipt_photo_id = message.photo[-1].file_id
        details = message.caption or "إيصال مرفق كصورة"
    elif message.text:
        details = message.text.strip()
    else:
        await message.answer("⚠️ الرجاء إرسال صورة إيصال الدفع أو كتابة بيانات التحويل في رسالة:")
        return

    currency = "USD" if method == "deposit_sham_usd" else "SYP"

    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(
            session=session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name or "مستخدم"
        )
        deposit = await create_deposit(
            session=session,
            user_id=user.id,
            method=method,
            amount=amount,
            currency=currency,
            details=details,
            receipt_photo_id=receipt_photo_id
        )

    await state.clear()

    # Confirm to user
    await message.answer(
        f"🎉 <b>تم إرسال طلب الإيداع رقم #{deposit.id} بنجاح!</b>\n\n"
        f"💰 <b>المبلغ:</b> {amount} {currency}\n"
        f"⏳ <b>الحالة:</b> قيد المراجعة من قبل الإدارة.\n"
        f"سيتم إضافة الرصيد إلى حسابك فور الموافقة عليه.",
        reply_markup=back_keyboard("menu_main"),
        parse_mode="HTML"
    )

    # Notify Admins
    admin_text = (
        f"📥 <b>طلب إيداع جديد #{deposit.id}</b>\n"
        f"👤 <b>المستخدم:</b> {user.full_name} (@{user.username or 'بدون'})\n"
        f"🆔 <b>ID:</b> <code>{user.telegram_id}</code>\n"
        f"💳 <b>الطريقة:</b> {method}\n"
        f"💰 <b>المبلغ:</b> {amount} {currency}\n"
        f"📝 <b>التفاصيل:</b> {details or 'لا يوجد'}"
    )

    kb = admin_deposit_action_keyboard(deposit.id)

    for admin_id in config.ADMIN_IDS:
        try:
            if receipt_photo_id:
                await bot.send_photo(
                    chat_id=admin_id,
                    photo=receipt_photo_id,
                    caption=admin_text,
                    reply_markup=kb,
                    parse_mode="HTML"
                )
            else:
                await bot.send_message(
                    chat_id=admin_id,
                    text=admin_text,
                    reply_markup=kb,
                    parse_mode="HTML"
                )
        except Exception as e:
            print(f"Error sending deposit alert to admin {admin_id}: {e}")
