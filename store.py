from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramBadRequest

from database.crud import (
    get_or_create_user,
    get_active_games,
    get_game_by_id,
    get_products_by_game,
    get_product_by_id,
    create_order
)

from database.database import AsyncSessionLocal

from keyboards.inline import (
    games_list_keyboard,
    products_list_keyboard,
    back_keyboard
)

from states.fsm import PurchaseStates
from config import config


router = Router()


async def safe_edit_message(message, text, keyboard):
    try:
        await message.edit_text(
            text=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    except TelegramBadRequest:
        await message.answer(
            text=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )


@router.callback_query(F.data == "menu_store")
async def cb_store_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()

    async with AsyncSessionLocal() as session:
        games = await get_active_games(session)

    text = (
        "🛒 <b>أقسام متجر الألعاب</b>\n\n"
        "اختر اللعبة المطلوبة لعرض المنتجات والأسعار المتاحة:"
    )

    await safe_edit_message(
        callback.message,
        text,
        games_list_keyboard(games)
    )

    await callback.answer()


@router.callback_query(F.data.startswith("game_select_"))
async def cb_select_game(callback: CallbackQuery):

    game_id = int(callback.data.split("_")[-1])

    async with AsyncSessionLocal() as session:

        game = await get_game_by_id(session, game_id)

        if not game:
            await callback.answer(
                "⚠️ اللعبة غير متوفرة حالياً",
                show_alert=True
            )
            return

        products = await get_products_by_game(session, game_id)


    text = (
        f"{game.icon} <b>{game.name}</b>\n"
        f"📝 <i>{game.description or 'اختر الباقة المناسبة:'}</i>\n\n"
        "👇 <b>الباقات المتاحة:</b>"
    )


    await safe_edit_message(
        callback.message,
        text,
        products_list_keyboard(products, game_id)
    )

    await callback.answer()


@router.callback_query(F.data.startswith("buy_product_"))
async def cb_buy_product(callback: CallbackQuery, state: FSMContext):

    product_id = int(callback.data.split("_")[-1])


    async with AsyncSessionLocal() as session:

        user = await get_or_create_user(
            session=session,
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name or "مستخدم"
        )

        product = await get_product_by_id(
            session,
            product_id
        )


    if not product:
        await callback.answer(
            "⚠️ المنتج غير متوفر",
            show_alert=True
        )
        return


    if user.balance < product.price:

        text = (
            "❌ <b>الرصيد غير كافي للشراء!</b>\n\n"
            f"📦 المنتج: {product.name}\n"
            f"💵 السعر: ${product.price:.2f}\n"
            f"💰 رصيدك: ${user.balance:.2f}"
        )

        await safe_edit_message(
            callback.message,
            text,
            back_keyboard("menu_deposit")
        )

        await callback.answer()
        return


    await state.update_data(
        selected_product_id=product.id
    )

    await state.set_state(
        PurchaseStates.waiting_for_player_info
    )


    text = (
        f"🛒 <b>طلب شراء: {product.name}</b>\n\n"
        f"💰 السعر: ${product.price:.2f}\n\n"
        f"📌 المطلوب: {product.required_field}\n\n"
        f"✍️ أرسل {product.required_field}:"
    )


    await safe_edit_message(
        callback.message,
        text,
        back_keyboard("menu_store")
    )

    await callback.answer()



@router.message(PurchaseStates.waiting_for_player_info)
async def process_player_info(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    player_info = message.text.strip() if message.text else ""

    if not player_info or len(player_info) < 3:
        await message.answer(
            "⚠️ الرجاء إرسال البيانات بشكل صحيح."
        )
        return


    data = await state.get_data()

    product_id = data.get(
        "selected_product_id"
    )


    async with AsyncSessionLocal() as session:

        product = await get_product_by_id(
            session,
            product_id
        )

        if not product:
            await message.answer(
                "⚠️ المنتج غير موجود."
            )
            await state.clear()
            return


        user = await get_or_create_user(
            session=session,
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name or "مستخدم"
        )


        order = await create_order(
            session=session,
            user_id=user.id,
            product_id=product.id,
            product_name=product.name,
            price=product.price,
            player_info=player_info
        )


    await state.clear()


    await message.answer(
        f"🎉 <b>تم إنشاء الطلب بنجاح!</b>\n\n"
        f"📦 رقم الطلب: #{order.id}\n"
        f"🎮 المنتج: {order.product_name}\n"
        f"💰 السعر: ${order.price:.2f}\n"
        f"🆔 البيانات: <code>{order.player_info}</code>",
        reply_markup=back_keyboard("menu_main"),
        parse_mode="HTML"
    )


    from keyboards.inline import admin_order_action_keyboard


    admin_msg = (
        f"🛍️ <b>طلب جديد #{order.id}</b>\n\n"
        f"👤 {user.full_name}\n"
        f"🆔 <code>{user.telegram_id}</code>\n"
        f"🎮 {order.product_name}\n"
        f"💰 ${order.price:.2f}"
    )


    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_message(
                chat_id=admin_id,
                text=admin_msg,
                reply_markup=admin_order_action_keyboard(order.id),
                parse_mode="HTML"
            )
        except Exception as e:
            print(e)