import os
from typing import List
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
    
    # Parse admin IDs list
    _raw_admin_ids = os.getenv("ADMIN_IDS", "123456789")
    ADMIN_IDS: List[int] = [
        int(x.strip()) for x in _raw_admin_ids.split(",") if x.strip().isdigit()
    ]
    
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///bot_database.db")
    
    BANNER_IMAGE_URL: str = os.getenv(
        "BANNER_IMAGE_URL",
        "https://images.unsplash.com/photo-1542751371-adc38448a05e?q=80&w=1200&auto=format&fit=crop"
    )
    
    SUPPORT_ADMIN_USERNAME: str = os.getenv("SUPPORT_ADMIN_USERNAME", "admin_support")
    
    # Payment details
    SHAM_CASH_USD_ADDRESS: str = os.getenv("SHAM_CASH_USD_ADDRESS", "SHAM-USD-99887766")
    SHAM_CASH_SYP_ADDRESS: str = os.getenv("SHAM_CASH_SYP_ADDRESS", "SHAM-SYP-11223344")
    SYRIATEL_CASH_NUMBER: str = os.getenv("SYRIATEL_CASH_NUMBER", "0991234567")

config = Config()
