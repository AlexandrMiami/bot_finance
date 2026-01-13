import os
from dotenv import load_dotenv

load_dotenv()

# Настройки бота
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8525876842:AAHS1CJNQOnOttcAeP4T0pfm4qnxtSukDTo")
DB_NAME = "finance.db"
ADMIN_ID = 1161532748  # Ваш Telegram ID

# Настройки логирования
LOGGING_CONFIG = {
    'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    'level': 'INFO'
}

# Эмодзи для дизайна
EMOJIS = {
    "main": "💰💎✨🎯📊📈📉",
    "menu": "🏠⚡🎮🔄📱",
    "money": {
        "income": "💵💰💎🟢",
        "expense": "💸📥🔴",
        "balance": "⚖️🏦"
    },
    "categories": {
        "income": {
            "salary": "💼",    # Зарплата
            "freelance": "👨‍💻", # Фриланс
            "business": "🏢",   # Бизнес
            "investment": "📈", # Инвестиции
            "gift": "🎁",       # Подарок
            "bonus": "🏆",      # Премия
            "custom": "➕"      # Добавить свою
        },
        "expense": {
            "food": "🍕",       # Еда
            "home": "🏠",       # Жилье
            "transport": "🚗",  # Транспорт
            "health": "💊",     # Здоровье
            "shopping": "🛍️",   # Покупки
            "entertainment": "🎬", # Развлечения
            "education": "📚",   # Образование
            "custom": "➕"      # Добавить свою
        }
    },
    "actions": {
        "add": "➕",
        "delete": "🗑️",
        "edit": "✏️",
        "view": "👁️",
        "back": "🔙",
        "home": "🏠",
        "refresh": "🔄",
        "settings": "⚙️"
    },
    "status": {
        "success": "✅🎉✨",
        "error": "❌⚠️",
        "info": "ℹ️💡",
        "warning": "⚠️🔔"
    }
}

# Базовые категории
BASE_CATEGORIES = {
    "income": [
        {"name": f"{EMOJIS['categories']['income']['salary']} Зарплата", "code": "salary"},
        {"name": f"{EMOJIS['categories']['income']['freelance']} Фриланс", "code": "freelance"},
        {"name": f"{EMOJIS['categories']['income']['business']} Бизнес", "code": "business"},
        {"name": f"{EMOJIS['categories']['income']['investment']} Инвестиции", "code": "investment"},
        {"name": f"{EMOJIS['categories']['income']['gift']} Подарки", "code": "gift"},
        {"name": f"{EMOJIS['categories']['income']['bonus']} Премии", "code": "bonus"},
        {"name": f"{EMOJIS['categories']['income']['custom']} Добавить свою", "code": "custom"}
    ],
    "expense": [
        {"name": f"{EMOJIS['categories']['expense']['food']} Еда", "code": "food"},
        {"name": f"{EMOJIS['categories']['expense']['home']} Жилье", "code": "home"},
        {"name": f"{EMOJIS['categories']['expense']['transport']} Транспорт", "code": "transport"},
        {"name": f"{EMOJIS['categories']['expense']['health']} Здоровье", "code": "health"},
        {"name": f"{EMOJIS['categories']['expense']['shopping']} Покупки", "code": "shopping"},
        {"name": f"{EMOJIS['categories']['expense']['entertainment']} Развлечения", "code": "entertainment"},
        {"name": f"{EMOJIS['categories']['expense']['education']} Образование", "code": "education"},
        {"name": f"{EMOJIS['categories']['expense']['custom']} Добавить свою", "code": "custom"}
    ]
}

# Дополнительные настройки для долгов и целей
DEBT_TYPES = {
    "i_owe": {"name": "Я должен", "emoji": "📤", "color": "🔴"},
    "owe_me": {"name": "Мне должны", "emoji": "📥", "color": "🟢"}
}

GOAL_STATUS = {
    "active": {"name": "Активная", "emoji": "🎯", "color": "🟡"},
    "completed": {"name": "Выполнена", "emoji": "✅", "color": "🟢"},
    "failed": {"name": "Провалена", "emoji": "❌", "color": "🔴"}
}