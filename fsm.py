from aiogram.fsm.state import State, StatesGroup

class DepositStates(StatesGroup):
    waiting_for_amount = State()
    waiting_for_receipt = State()
    waiting_for_details = State()

class PurchaseStates(StatesGroup):
    waiting_for_player_info = State()

class SupportStates(StatesGroup):
    waiting_for_ticket_message = State()

class AdminStates(StatesGroup):
    waiting_for_user_id_balance = State()
    waiting_for_balance_amount = State()
    waiting_for_broadcast_message = State()
    
    waiting_for_deposit_rejection_reason = State()
    waiting_for_order_delivery_code = State()
    waiting_for_order_rejection_reason = State()
    
    waiting_for_new_product_game = State()
    waiting_for_new_product_name = State()
    waiting_for_new_product_price = State()
    waiting_for_new_product_field = State()
