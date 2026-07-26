from database.models import User

def format_currency(amount: float, currency: str = "USD") -> str:
    if currency == "SYP":
        return f"{amount:,.0f} ل.س"
    return f"${amount:,.2f}"

def get_rank_badge(total_spent: float) -> str:
    if total_spent >= 200.0:
        return "🥇 عميل VIP"
    elif total_spent >= 50.0:
        return "🥈 عميل مميز"
    return "🥉 عضو جديد"
