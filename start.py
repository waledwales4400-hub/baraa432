from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from config import config
from database.crud import get_or_create_user
from database.database import AsyncSessionLocal
from keyboards.inline import main_menu_keyboard

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    
    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(
            session=session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name or "مستخدم"
        )
        is_admin = user.is_admin

    caption_text = (
        f"👋 <b>مرحباً بك عزيزي {message.from_user.full_name}!</b>\n\n"
        f"🎮 <b>متجر الألعاب الإلكترونية الأول والمعتمد!</b>\n"
        f"⚡ نوفر لك خدمات شحن الألعاب الفورية، البطاقات الإلكترونية ورصيد المحافظ بأعلى أمان وأسرع تنفيذ.\n\n"
        f"💰 <b>رصيدك الحالي:</b> <code>${user.balance:.2f}</code>\n"
        f"🎖️ <b>رتبتك:</b> {user.rank}\n\n"
        f"👇 <i>اختر الخدمة المطلوبة من القائمة أدناه:</i>"
    )

    kb = main_menu_keyboard(is_admin=is_admin)

    if config.BANNER_IMAGE_URL:
        try:
            await message.answer_photo(
                photo=config.BANNER_IMAGE_URL,
                caption=caption_text,
                reply_markup=kb,
                parse_mode="HTML"
            )
            return
        except Exception:
            pass

    await message.answer(text=caption_text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data == "menu_main")
async def cb_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    
    async with AsyncSessionLocal() as session:
        user = await get_or_create_user(
            session=session,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name or "مستخدم"
        )
        is_admin = user.is_admin

    text = (
        f"🏠 <b>القائمة الرئيسية</b>\n\n"
        f"👤 <b>المستخدم:</b> {user.full_name}\n"
        f"💰 <b>الرصيد:</b> <code>${user.balance:.2f}</code>\n"
        f"🎖️ <b>الرتبة:</b> {user.rank}\n\n"
        f"👇 <i>اختر من الخيارات التالية:</i>"
    )

    kb = main_menu_keyboard(is_admin=is_admin)

    try:
        await callback.message.edit_text(text=text, reply_markup=kb, parse_mode="HTML")
    except Exception:
        await callback.message.answer(text=text, reply_markup=kb, parse_mode="HTML")
    await callback.answer()
