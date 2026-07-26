from datetime import datetime
from sqlalchemy import (
    Column, Integer, BigInteger, String, Float, Boolean, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, index=True, nullable=False)
    username = Column(String(255), nullable=True)
    full_name = Column(String(255), nullable=False, default="User")
    balance = Column(Float, default=0.0, nullable=False)  # USD
    total_spent = Column(Float, default=0.0, nullable=False)  # USD
    orders_count = Column(Integer, default=0, nullable=False)
    rank = Column(String(50), default="🥉 عضو جديد", nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    deposits = relationship("Deposit", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")
    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")
    tickets = relationship("SupportTicket", back_populates="user", cascade="all, delete-orphan")

    def update_rank(self):
        """Update rank based on total spent amount."""
        if self.total_spent >= 200.0:
            self.rank = "🥇 عميل VIP"
        elif self.total_spent >= 50.0:
            self.rank = "🥈 عميل مميز"
        else:
            self.rank = "🥉 عضو جديد"


class Game(Base):
    __tablename__ = "games"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    code = Column(String(50), unique=True, nullable=False)  # e.g., 'pubg'
    icon = Column(String(50), default="🎮")
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    sort_order = Column(Integer, default=0, nullable=False)

    products = relationship("Product", back_populates="game", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    game_id = Column(Integer, ForeignKey("games.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)  # e.g., "60 UC"
    price = Column(Float, nullable=False)  # USD price
    description = Column(Text, nullable=True)
    required_field = Column(String(255), default="ID اللاعب (Player ID)", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    game = relationship("Game", back_populates="products")
    orders = relationship("Order", back_populates="product")


class Deposit(Base):
    __tablename__ = "deposits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    method = Column(String(100), nullable=False)  # sham_cash_usd, sham_cash_syp, syriatel_cash
    amount = Column(Float, nullable=False)
    currency = Column(String(20), default="USD", nullable=False)
    details = Column(Text, nullable=True)  # transaction code / wallet info
    receipt_photo_id = Column(String(512), nullable=True)  # Telegram File ID
    status = Column(String(50), default="pending", nullable=False)  # pending, approved, rejected
    admin_notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="deposits")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    product_name = Column(String(255), nullable=False)
    price = Column(Float, nullable=False)
    player_info = Column(String(255), nullable=False)  # Player ID or Account details
    status = Column(String(50), default="pending", nullable=False)  # pending, processing, completed, rejected
    delivery_code = Column(Text, nullable=True)  # Gift card / top-up code or notes
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="orders")
    product = relationship("Product", back_populates="orders")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)  # deposit, purchase, refund, admin_adjustment
    amount = Column(Float, nullable=False)
    description = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="transactions")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(50), default="open", nullable=False)  # open, answered, closed
    admin_reply = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="tickets")
