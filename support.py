from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from database.crud import get_or_create_user, create_support_ticket
from database.database import AsyncSessionLocal
from keyboards.inline import support_keyboard, back_keyboard
from states.fsm import SupportStates
from config import config

router = Router()

@router.callback_query(F.data == "menu_support")
async def cb_support_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    text = (
        "🎧 <b>مركز خدمة العملاء والدعم الفني</b>\n\n"
        "يسعدنا خدمتك ومساعدتك في أي وقت!\n"
        "يمكنك للتواصل المباشر معنا عبر الحساب الرسمي أو إنشاء تذكرة دعم بالبوت:"
    )
    await callback.message.edit_text(
        text=text,
        reply_markup=support_keyboard(),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data == "create_ticket")
async def cb_create_ticket(callback: CallbackQuery, state: FSMContext):
    await state.set_state(SupportStates.waiting_for_ticket_message)
    text = (
        "📩 <b>إنشاء تذكرة دعم فني جديدة</b>\n\n"
        "الرجاء كتابة رسالتك أو استفسارك بالتفصيل الآن وسيقوم فريق الدعم بالرد عليك:"
    )
    await callback.message.edit_text(text=text, reply_markup=back_keyboard("menu_support"), parse_mode="HTML")
    await callback.answer()


@router.message(SupportStates.waiting_for_ticket_message)
async def process_ticket_message(message: Message, state: FSMContext, bot: Bot):
    msg_text = message.text.strip() if message.text else ""
    if not msg_text or len(msg_text) < 5:
        await message.answer("⚠️ الرجاء كتابة الرسالة بوضوح (5 حروف على الأقل):")
        return

    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(
            session=session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name or "مستخدم"
        )
        ticket = await create_support_ticket(session, user.id, msg_text)

    await state.clear()

    await message.answer(
        f"✅ <b>تم استلام تذكرتك رقم #{ticket.id} بنجاح!</b>\n"
        f"سيقوم فريق الدعم الفني بالرد عليك في أقرب وقت ممكن.",
        reply_markup=back_keyboard("menu_main"),
        parse_mode="HTML"
    )

    # Notify Admins
    admin_alert = (
        f"📩 <b>تذكرة دعم فني جديدة #{ticket.id}</b>\n"
        f"👤 <b>المرسل:</b> {user.full_name} (@{user.username or 'بدون'})\n"
        f"🆔 <b>User ID:</b> <code>{user.telegram_id}</code>\n\n"
        f"💬 <b>نص الرسالة:</b>\n{msg_text}\n\n"
        f"💡 للرد استخدم الأمر:\n<code>/reply {ticket.id} نص الرد هنا</code>"
    )

    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(chat_id=admin_id, text=admin_alert, parse_mode="HTML")
        except Exception:
            pass
