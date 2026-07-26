from typing import Optional, List
from sqlalchemy import select, update, func, desc
from sqlalchemy.ext.asyncio import AsyncSession
from database.models import User, Game, Product, Deposit, Order, Transaction, SupportTicket
from config import config

# --- USER CRUD ---
async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: Optional[str] = None,
    full_name: str = "User"
) -> User:
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    user = result.scalar_one_or_none()

    is_admin = telegram_id in config.ADMIN_IDS

    if not user:
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            balance=0.0,
            total_spent=0.0,
            orders_count=0,
            is_admin=is_admin
        )
        session.add(user)
        await session.commit()
        await session.refresh(user)
    else:
        # Update username/full_name if changed
        updated = False
        if user.username != username:
            user.username = username
            updated = True
        if user.full_name != full_name:
            user.full_name = full_name
            updated = True
        if is_admin and not user.is_admin:
            user.is_admin = True
            updated = True
        if updated:
            await session.commit()
            await session.refresh(user)

    return user

async def get_user_by_telegram_id(session: AsyncSession, telegram_id: int) -> Optional[User]:
    stmt = select(User).where(User.telegram_id == telegram_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def get_user_by_id(session: AsyncSession, user_id: int) -> Optional[User]:
    stmt = select(User).where(User.id == user_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def update_user_balance(
    session: AsyncSession,
    user_id: int,
    amount: float,
    tx_type: str,
    description: str
) -> User:
    """Add or subtract user balance and log transaction."""
    user = await session.get(User, user_id)
    if not user:
        raise ValueError("User not found")

    user.balance += amount
    if user.balance < 0:
        user.balance = 0.0

    tx = Transaction(
        user_id=user.id,
        type=tx_type,
        amount=amount,
        description=description
    )
    session.add(tx)
    await session.commit()
    await session.refresh(user)
    return user


# --- GAMES & PRODUCTS CRUD ---
async def get_active_games(session: AsyncSession) -> List[Game]:
    stmt = select(Game).where(Game.is_active == True).order_by(Game.sort_order)
    result = await session.execute(stmt)
    return list(result.scalars().all())

async def get_game_by_id(session: AsyncSession, game_id: int) -> Optional[Game]:
    stmt = select(Game).where(Game.id == game_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def get_products_by_game(session: AsyncSession, game_id: int) -> List[Product]:
    stmt = select(Product).where(
        Product.game_id == game_id,
        Product.is_active == True
    ).order_by(Product.price)
    result = await session.execute(stmt)
    return list(result.scalars().all())

async def get_product_by_id(session: AsyncSession, product_id: int) -> Optional[Product]:
    stmt = select(Product).where(Product.id == product_id)
    result = await session.execute(stmt)
    return result.scalar_one_or_none()

async def add_product(
    session: AsyncSession,
    game_id: int,
    name: str,
    price: float,
    required_field: str = "Player ID"
) -> Product:
    prod = Product(
        game_id=game_id,
        name=name,
        price=price,
        required_field=required_field,
        is_active=True
    )
    session.add(prod)
    await session.commit()
    await session.refresh(prod)
    return prod


# --- DEPOSIT CRUD ---
async def create_deposit(
    session: AsyncSession,
    user_id: int,
    method: str,
    amount: float,
    currency: str = "USD",
    details: Optional[str] = None,
    receipt_photo_id: Optional[str] = None
) -> Deposit:
    deposit = Deposit(
        user_id=user_id,
        method=method,
        amount=amount,
        currency=currency,
        details=details,
        receipt_photo_id=receipt_photo_id,
        status="pending"
    )
    session.add(deposit)
    await session.commit()
    await session.refresh(deposit)
    return deposit

async def approve_deposit(session: AsyncSession, deposit_id: int, admin_notes: Optional[str] = None) -> Deposit:
    stmt = select(Deposit).where(Deposit.id == deposit_id)
    result = await session.execute(stmt)
    deposit = result.scalar_one_or_none()

    if not deposit or deposit.status != "pending":
        raise ValueError("Deposit not found or already processed")

    deposit.status = "approved"
    deposit.admin_notes = admin_notes

    # Credit user balance
    user = await session.get(User, deposit.user_id)
    if user:
        user.balance += deposit.amount
        tx = Transaction(
            user_id=user.id,
            type="deposit",
            amount=deposit.amount,
            description=f"إيداع مقبول (#{deposit.id} - {deposit.method.upper()})"
        )
        session.add(tx)

    await session.commit()
    await session.refresh(deposit)
    return deposit

async def reject_deposit(session: AsyncSession, deposit_id: int, admin_notes: Optional[str] = None) -> Deposit:
    stmt = select(Deposit).where(Deposit.id == deposit_id)
    result = await session.execute(stmt)
    deposit = result.scalar_one_or_none()

    if not deposit or deposit.status != "pending":
        raise ValueError("Deposit not found or already processed")

    deposit.status = "rejected"
    deposit.admin_notes = admin_notes
    await session.commit()
    await session.refresh(deposit)
    return deposit

async def get_pending_deposits(session: AsyncSession) -> List[Deposit]:
    stmt = select(Deposit).where(Deposit.status == "pending").order_by(desc(Deposit.created_at))
    result = await session.execute(stmt)
    return list(result.scalars().all())

async def get_user_deposits(session: AsyncSession, user_id: int, limit: int = 10) -> List[Deposit]:
    stmt = select(Deposit).where(Deposit.user_id == user_id).order_by(desc(Deposit.created_at)).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


# --- ORDER CRUD ---
async def create_order(
    session: AsyncSession,
    user_id: int,
    product_id: int,
    product_name: str,
    price: float,
    player_info: str
) -> Order:
    user = await session.get(User, user_id)
    if not user:
        raise ValueError("User not found")

    if user.balance < price:
        raise ValueError("Insufficient balance")

    # Deduct balance immediately upon order creation
    user.balance -= price
    user.total_spent += price
    user.orders_count += 1
    user.update_rank()

    order = Order(
        user_id=user.id,
        product_id=product_id,
        product_name=product_name,
        price=price,
        player_info=player_info,
        status="pending"
    )
    session.add(order)

    tx = Transaction(
        user_id=user.id,
        type="purchase",
        amount=-price,
        description=f"شراء {product_name} - للاعب ({player_info})"
    )
    session.add(tx)

    await session.commit()
    await session.refresh(order)
    return order

async def update_order_status(
    session: AsyncSession,
    order_id: int,
    status: str,
    delivery_code: Optional[str] = None
) -> Order:
    stmt = select(Order).where(Order.id == order_id)
    result = await session.execute(stmt)
    order = result.scalar_one_or_none()

    if not order:
        raise ValueError("Order not found")

    # If rejected, refund balance to user
    if status == "rejected" and order.status != "rejected":
        user = await session.get(User, order.user_id)
        if user:
            user.balance += order.price
            user.total_spent -= order.price
            if user.total_spent < 0:
                user.total_spent = 0.0
            user.update_rank()

            tx = Transaction(
                user_id=user.id,
                type="refund",
                amount=order.price,
                description=f"استرجاع قيمة الطلب المرفوض #{order.id} ({order.product_name})"
            )
            session.add(tx)

    order.status = status
    if delivery_code:
        order.delivery_code = delivery_code

    await session.commit()
    await session.refresh(order)
    return order

async def get_user_orders(session: AsyncSession, user_id: int, limit: int = 15) -> List[Order]:
    stmt = select(Order).where(Order.user_id == user_id).order_by(desc(Order.created_at)).limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())

async def get_pending_orders(session: AsyncSession) -> List[Order]:
    stmt = select(Order).where(Order.status.in_(["pending", "processing"])).order_by(desc(Order.created_at))
    result = await session.execute(stmt)
    return list(result.scalars().all())


# --- SUPPORT & TICKET CRUD ---
async def create_support_ticket(session: AsyncSession, user_id: int, message: str) -> SupportTicket:
    ticket = SupportTicket(
        user_id=user_id,
        message=message,
        status="open"
    )
    session.add(ticket)
    await session.commit()
    await session.refresh(ticket)
    return ticket

async def reply_support_ticket(session: AsyncSession, ticket_id: int, reply_text: str) -> SupportTicket:
    ticket = await session.get(SupportTicket, ticket_id)
    if not ticket:
        raise ValueError("Ticket not found")

    ticket.admin_reply = reply_text
    ticket.status = "answered"
    await session.commit()
    await session.refresh(ticket)
    return ticket


# --- STATS & ADMIN HELPERS ---
async def get_system_stats(session: AsyncSession) -> dict:
    users_count = (await session.execute(select(func.count(User.id)))).scalar_one()
    total_revenue = (await session.execute(select(func.sum(User.total_spent)))).scalar_one() or 0.0
    pending_deposits_count = (await session.execute(select(func.count(Deposit.id)).where(Deposit.status == "pending"))).scalar_one()
    pending_orders_count = (await session.execute(select(func.count(Order.id)).where(Order.status.in_(["pending", "processing"])))).scalar_one()

    return {
        "users_count": users_count,
        "total_revenue": total_revenue,
        "pending_deposits_count": pending_deposits_count,
        "pending_orders_count": pending_orders_count
    }

async def get_all_users(session: AsyncSession) -> List[User]:
    stmt = select(User).order_by(desc(User.created_at))
    result = await session.execute(stmt)
    return list(result.scalars().all())
