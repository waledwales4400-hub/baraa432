from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from config import config
from database.crud import (
    get_user_by_telegram_id,
    update_user_balance,
    get_all_users,
    get_active_games,
    add_product,
    reply_support_ticket
)
from database.database import AsyncSessionLocal
from keyboards.inline import back_keyboard
from states.fsm import AdminStates

router = Router()

def is_admin_check(telegram_id: int) -> bool:
    return telegram_id in config.ADMIN_IDS

# --- MANUAL BALANCE ADJUSTMENT ---
@router.callback_query(F.data == "admin_edit_user_balance")
async def cb_start_balance_edit(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        return

    await state.set_state(AdminStates.waiting_for_user_id_balance)
    text = (
        "💳 <b>تعديل رصيد مستخدم يدوياً</b>\n\n"
        "أدخل معرف التليجرام (Telegram User ID) الخاص بالمستخدم المراد تعديل رصيده:"
    )
    await callback.message.edit_text(text=text, reply_markup=back_keyboard("admin_dashboard"), parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.waiting_for_user_id_balance)
async def process_user_id_for_balance(message: Message, state: FSMContext):
    if not is_admin_check(message.from_user.id):
        return

    try:
        target_tg_id = int(message.text.strip())
    except ValueError:
        await message.answer("⚠️ أدخل رقم Telegram ID صحيح (أرقام فقط):")
        return

    async with AsyncSessionLocal() as session:
        user = await get_user_by_telegram_id(session, target_tg_id)

    if not user:
        await message.answer("⚠️ المستخدم غير مسجل في قاعدة بيانات البوت!")
        return

    await state.update_data(target_user_id=user.id, target_tg_id=user.telegram_id)
    await state.set_state(AdminStates.waiting_for_balance_amount)

    text = (
        f"👤 <b>المستخدم:</b> {user.full_name} (@{user.username or 'بدون'})\n"
        f"💰 <b>الرصيد الحالي:</b> ${user.balance:.2f}\n\n"
        f"أدخل المبلغ المراد إضافته (مثال: 10 أو 25.5) أو خصمه (مثال: -5):"
    )
    await message.answer(text=text, parse_mode="HTML")


@router.message(AdminStates.waiting_for_balance_amount)
async def process_balance_amount_change(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_check(message.from_user.id):
        return

    try:
        amount = float(message.text.strip())
    except ValueError:
        await message.answer("⚠️ أدخل رقم مبلغ صحيح (مثال: 10 أو -5):")
        return

    data = await state.get_data()
    target_user_id = data.get("target_user_id")

    async with AsyncSessionLocal() as session:
        try:
            updated_user = await update_user_balance(
                session=session,
                user_id=target_user_id,
                amount=amount,
                tx_type="admin_adjustment",
                description=f"تعديل رصيد يدوي بواسطة الأدمن ({amount:+.2f}$)"
            )
        except Exception as e:
            await message.answer(f"⚠️ خطأ: {e}")
            await state.clear()
            return

    await state.clear()
    await message.answer(
        f"✅ تم تعديل الرصيد بنجاح!\n"
        f"👤 <b>المستخدم:</b> {updated_user.full_name}\n"
        f"💰 <b>الرصيد الجديد:</b> ${updated_user.balance:.2f}",
        parse_mode="HTML"
    )

    # Notify user
    try:
        await bot.send_message(
            chat_id=updated_user.telegram_id,
            text=(
                f"⚙️ <b>تعديل رصيد من الإدارة</b>\n\n"
                f"تم {'إضافة' if amount >= 0 else 'خصم'} مبلغ <b>${abs(amount):.2f}</b> إلى محفظتك.\n"
                f"💰 <b>رصيدك الجديد:</b> ${updated_user.balance:.2f}"
            ),
            parse_mode="HTML"
        )
    except Exception:
        pass


# --- BROADCAST ---
@router.callback_query(F.data == "admin_broadcast")
async def cb_start_broadcast(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        return

    await state.set_state(AdminStates.waiting_for_broadcast_message)
    text = (
        "📢 <b>إرسال إذاعة عامة لجميع أعضاء البوت</b>\n\n"
        "اكتب النص المراد إرساله لجميع المسجلين بالبوت:"
    )
    await callback.message.edit_text(text=text, reply_markup=back_keyboard("admin_dashboard"), parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.waiting_for_broadcast_message)
async def process_broadcast(message: Message, state: FSMContext, bot: Bot):
    if not is_admin_check(message.from_user.id):
        return

    broadcast_text = message.text or message.caption or ""
    if not broadcast_text:
        await message.answer("⚠️ اكتب نص الإذاعة:")
        return

    async with AsyncSessionLocal() as session:
        users = await get_all_users(session)

    await state.clear()
    await message.answer(f"🚀 جاري إرسال الإذاعة إلى {len(users)} مستخدم...")

    success, failed = 0, 0
    for u in users:
        try:
            await bot.send_message(chat_id=u.telegram_id, text=broadcast_text, parse_mode="HTML")
            success += 1
        except Exception:
            failed += 1

    await message.answer(
        f"✅ <b>اكتملت الإذاعة!</b>\n"
        f"🎯 <b>الناجح:</b> {success}\n"
        f"⚠️ <b>الفاشل:</b> {failed}",
        parse_mode="HTML"
    )


# --- REPLY TO SUPPORT TICKET VIA COMMAND ---
@router.message(Command("reply"))
async def cmd_reply_ticket(message: Message, bot: Bot):
    if not is_admin_check(message.from_user.id):
        return

    parts = message.text.split(maxsplit=2)
    if len(parts) < 3 or not parts[1].isdigit():
        await message.answer("⚠️ الاستخدام الصحيح:\n<code>/reply <رقم_التذكرة> نص الرد هنا</code>", parse_mode="HTML")
        return

    ticket_id = int(parts[1])
    reply_text = parts[2]

    async with AsyncSessionLocal() as session:
        try:
            ticket = await reply_support_ticket(session, ticket_id, reply_text)
            from database.crud import get_user_by_id
            user = await get_user_by_id(session, ticket.user_id)
        except ValueError as e:
            await message.answer(f"⚠️ {e}")
            return

    await message.answer(f"✅ تم الرد على التذكرة #{ticket_id} وإشعار المستخدم.")

    if user:
        try:
            await bot.send_message(
                chat_id=user.telegram_id,
                text=(
                    f"📩 <b>رد من فريق الدعم الفني على تذكرتك #{ticket.id}:</b>\n\n"
                    f"💬 <b>نص الرد:</b>\n{reply_text}"
                ),
                parse_mode="HTML"
            )
        except Exception:
            pass


# --- PRODUCT MANAGEMENT ---
@router.callback_query(F.data == "admin_manage_products")
async def cb_manage_products(callback: CallbackQuery, state: FSMContext):
    if not is_admin_check(callback.from_user.id):
        return

    async with AsyncSessionLocal() as session:
        games = await get_active_games(session)

    await state.set_state(AdminStates.waiting_for_new_product_game)
    text = "➕ <b>إضافة منتج جديد</b>\n\nاختر اللعبة المراد إضافة باقة شحن إليها:"
    
    from keyboards.inline import games_list_keyboard
    await callback.message.edit_text(text=text, reply_markup=games_list_keyboard(games), parse_mode="HTML")
    await callback.answer()


@router.callback_query(AdminStates.waiting_for_new_product_game, F.data.startswith("game_select_"))
async def cb_product_select_game(callback: CallbackQuery, state: FSMContext):
    game_id = int(callback.data.split("_")[-1])
    await state.update_data(new_prod_game_id=game_id)
    await state.set_state(AdminStates.waiting_for_new_product_name)

    await callback.message.answer("✍️ <b>أدخل اسم الباقة الجديدة (مثال: 1000 Diamond):</b>", parse_mode="HTML")
    await callback.answer()


@router.message(AdminStates.waiting_for_new_product_name)
async def process_new_prod_name(message: Message, state: FSMContext):
    name = message.text.strip() if message.text else ""
    if not name:
        await message.answer("⚠️ ادخل اسم الباقة:")
        return

    await state.update_data(new_prod_name=name)
    await state.set_state(AdminStates.waiting_for_new_product_price)
    await message.answer("💰 <b>أدخل سعر الباقة بالدولار (مثال: 5.50):</b>", parse_mode="HTML")


@router.message(AdminStates.waiting_for_new_product_price)
async def process_new_prod_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.strip())
        if price <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("⚠️ أدخل سعر صحيح وموجب:")
        return

    data = await state.get_data()
    game_id = data.get("new_prod_game_id")
    name = data.get("new_prod_name")

    async with AsyncSessionLocal() as session:
        prod = await add_product(
            session=session,
            game_id=game_id,
            name=name,
            price=price,
            required_field="Player ID"
        )

    await state.clear()
    await message.answer(
        f"🎉 <b>تمت إضافة المنتج بنجاح!</b>\n\n"
        f"📦 <b>الاسم:</b> {prod.name}\n"
        f"💵 <b>السعر:</b> ${prod.price:.2f}",
        parse_mode="HTML"
    )
