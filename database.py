from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from config import config
from database.models import Base, Game, Product

engine = create_async_engine(config.DATABASE_URL, echo=False)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def seed_initial_data():
    """Seed initial gaming categories and products if database is empty."""
    async with AsyncSessionLocal() as session:
        from sqlalchemy import select
        result = await session.execute(select(Game))
        existing_games = result.scalars().all()
        
        if not existing_games:
            default_games = [
                {
                    "name": "PUBG Mobile",
                    "code": "pubg",
                    "icon": "🔫",
                    "description": "شحن شدات ببجي موبايل عن طريق الايدي ID",
                    "sort_order": 1,
                    "products": [
                        {"name": "60 UC", "price": 1.20, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "325 UC", "price": 5.50, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "660 UC", "price": 10.50, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "1800 UC", "price": 26.00, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "3850 UC", "price": 52.00, "required_field": "Player ID (معرف اللاعب)"},
                    ]
                },
                {
                    "name": "Free Fire",
                    "code": "freefire",
                    "icon": "🔥",
                    "description": "شحن مجوهرات فري فاير عن طريق الايدي ID",
                    "sort_order": 2,
                    "products": [
                        {"name": "100 + 10 مجوهرات", "price": 1.10, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "210 + 21 مجوهرات", "price": 2.20, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "530 + 53 مجوهرات", "price": 5.30, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "1080 + 108 مجوهرات", "price": 10.50, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "عضوية أسبوعية", "price": 2.50, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "عضوية شهرية", "price": 10.00, "required_field": "Player ID (معرف اللاعب)"},
                    ]
                },
                {
                    "name": "Lords Mobile",
                    "code": "lordsmobile",
                    "icon": "🏰",
                    "description": "شحن جواهر ولوردز موبايل إيغوه",
                    "sort_order": 3,
                    "products": [
                        {"name": "110 Diamonds", "price": 1.00, "required_field": "IGG ID"},
                        {"name": "570 Diamonds", "price": 5.00, "required_field": "IGG ID"},
                        {"name": "1150 Diamonds", "price": 10.00, "required_field": "IGG ID"},
                        {"name": "2400 Diamonds", "price": 20.00, "required_field": "IGG ID"},
                    ]
                },
                {
                    "name": "eFootball / PES",
                    "code": "pes",
                    "icon": "⚽",
                    "description": "شحن كوينز إي فوتبول بيس",
                    "sort_order": 4,
                    "products": [
                        {"name": "130 Coins", "price": 1.50, "required_field": "Konami ID / Player ID"},
                        {"name": "550 Coins", "price": 5.80, "required_field": "Konami ID / Player ID"},
                        {"name": "1040 Coins", "price": 10.90, "required_field": "Konami ID / Player ID"},
                        {"name": "2130 Coins", "price": 21.50, "required_field": "Konami ID / Player ID"},
                    ]
                },
                {
                    "name": "Jawaker",
                    "code": "jawaker",
                    "icon": "🃏",
                    "description": "شحن توكنز جواكر",
                    "sort_order": 5,
                    "products": [
                        {"name": "10,000 Tokens", "price": 1.20, "required_field": "Jawaker Number (رقم الحساب)"},
                        {"name": "50,000 Tokens", "price": 5.50, "required_field": "Jawaker Number (رقم الحساب)"},
                        {"name": "110,000 Tokens", "price": 11.00, "required_field": "Jawaker Number (رقم الحساب)"},
                        {"name": "250,000 Tokens", "price": 24.00, "required_field": "Jawaker Number (رقم الحساب)"},
                        {"name": "باشا لمدة شهر", "price": 6.50, "required_field": "Jawaker Number (رقم الحساب)"},
                    ]
                },
                {
                    "name": "Delta Force",
                    "code": "deltaforce",
                    "icon": "💥",
                    "description": "شحن عملات ديلتا فورس",
                    "sort_order": 6,
                    "products": [
                        {"name": "60 Coins", "price": 1.20, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "300 Coins", "price": 5.50, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "680 Coins", "price": 11.00, "required_field": "Player ID (معرف اللاعب)"},
                        {"name": "1480 Coins", "price": 22.00, "required_field": "Player ID (معرف اللاعب)"},
                    ]
                }
            ]

            for g_data in default_games:
                game = Game(
                    name=g_data["name"],
                    code=g_data["code"],
                    icon=g_data["icon"],
                    description=g_data["description"],
                    sort_order=g_data["sort_order"]
                )
                session.add(game)
                await session.flush()  # to get game.id

                for p_data in g_data["products"]:
                    prod = Product(
                        game_id=game.id,
                        name=p_data["name"],
                        price=p_data["price"],
                        required_field=p_data["required_field"]
                    )
                    session.add(prod)

            await session.commit()

async def init_db():
    """Initialize tables and seed database."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await seed_initial_data()
