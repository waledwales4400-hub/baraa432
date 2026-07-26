from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder
from typing import List, Optional
from database.models import Game, Product, Deposit, Order
from config import config

# --- MAIN MENU KEYBOARD ---
def main_menu_keyboard(is_admin: bool = False) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    
    builder.button(text="💰 إيداع رصيد", callback_data="menu_deposit")
    builder.button(text="🛒 أقسام المتجر", callback_data="menu_store")
    
    builder.button(text="📦 طلباتي", callback_data="menu_orders")
    builder.button(text="👤 حسابي", callback_data="menu_profile")
    
    builder.button(text="🎧 خدمة العملاء", callback_data="menu_support")
    
    if is_admin:
        builder.button(text="⚙️ لوحة التحكم الأدمن", callback_data="admin_dashboard")
        
    builder.adjust(2, 2, 1) if not is_admin else builder.adjust(2, 2, 1, 1)
    return builder.as_markup()

# --- BACK TO MAIN MENU BUTTON ---
def back_to_main_button() -> InlineKeyboardButton:
    return InlineKeyboardButton(text="🔙 القائمة الرئيسية", callback_data="menu_main")

def back_keyboard(target_callback: str = "menu_main") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🔙 عودة", callback_data=target_callback)
    return builder.as_markup()


# --- DEPOSIT KEYBOARDS ---
def deposit_methods_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="💵 شام كاش", callback_data="deposit_method_sham")
    builder.button(text="📱 سيرياتيل كاش", callback_data="deposit_method_syriatel")
    builder.button(text="🔙 القائمة الرئيسية", callback_data="menu_main")
    builder.adjust(2, 1)
    return builder.as_markup()

def sham_cash_currencies_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="🇺🇸 شام كاش دولار", callback_data="deposit_sham_usd")
    builder.button(text="🇸🇾 شام كاش ليرة سورية", callback_data="deposit_sham_syp")
    builder.button(text="🔙 طرق الإيداع", callback_data="menu_deposit")
    builder.adjust(1, 1, 1)
    return builder.as_markup()


# --- STORE & GAMES KEYBOARDS ---
def games_list_keyboard(games: List[Game]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for game in games:
        builder.button(
            text=f"{game.icon} {game.name}",
            callback_data=f"game_select_{game.id}"
        )
    builder.button(text="🔙 القائمة الرئيسية", callback_data="menu_main")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()

def products_list_keyboard(products: List[Product], game_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for prod in products:
        builder.button(
            text=f"💎 {prod.name} - {prod.price:.2f}$",
            callback_data=f"buy_product_{prod.id}"
        )
    builder.button(text="🔙 أقسام المتجر", callback_data="menu_store")
    builder.adjust(1)
    return builder.as_markup()

def confirm_buy_keyboard(product_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ تأكيد الشراء واستكمال البيانات", callback_data=f"confirm_buy_{product_id}")
    builder.button(text="❌ إلغاء", callback_data="menu_store")
    builder.adjust(1, 1)
    return builder.as_markup()


# --- SUPPORT KEYBOARD ---
def support_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    if config.SUPPORT_ADMIN_USERNAME:
        builder.button(
            text="💬 التحدث مع الدعم المباشر",
            url=f"https://t.me/{config.SUPPORT_ADMIN_USERNAME.replace('@', '')}"
        )
    builder.button(text="📩 إنشاء تذكرة دعم بالبوت", callback_data="create_ticket")
    builder.button(text="🔙 القائمة الرئيسية", callback_data="menu_main")
    builder.adjust(1, 1, 1)
    return builder.as_markup()


# --- ADMIN KEYBOARDS ---
def admin_panel_keyboard() -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="📥 طلبات الإيداع المعلقة", callback_data="admin_pending_deposits")
    builder.button(text="🛍️ طلبات الشراء المعلقة", callback_data="admin_pending_orders")
    
    builder.button(text="📊 الإحصائيات الشاملة", callback_data="admin_stats")
    builder.button(text="➕ إضافة / إدارة المنتجات", callback_data="admin_manage_products")
    
    builder.button(text="💳 تعديل رصيد مستخدم", callback_data="admin_edit_user_balance")
    builder.button(text="📢 إرسال إذاعة عامة (Broadcast)", callback_data="admin_broadcast")
    
    builder.button(text="🔙 القائمة الرئيسية", callback_data="menu_main")
    builder.adjust(2, 2, 2, 1)
    return builder.as_markup()

def admin_deposit_action_keyboard(deposit_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ قبول الإيداع", callback_data=f"admin_dep_approve_{deposit_id}")
    builder.button(text="❌ رفض الإيداع", callback_data=f"admin_dep_reject_{deposit_id}")
    builder.adjust(2)
    return builder.as_markup()

def admin_order_action_keyboard(order_id: int) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="✅ إكمال الطلب وتسليمه", callback_data=f"admin_ord_complete_{order_id}")
    builder.button(text="❌ رفض الطلب واسترجاع الرصيد", callback_data=f"admin_ord_reject_{order_id}")
    builder.adjust(2)
    return builder.as_markup()
