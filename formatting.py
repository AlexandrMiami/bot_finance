from datetime import datetime, timedelta
from typing import Optional, Tuple
from config import EMOJIS


def format_amount(amount: float) -> str:
    """Красивое форматирование суммы"""
    if amount >= 1000000:
        return f"{amount / 1000000:.1f}M ₽"
    elif amount >= 1000:
        return f"{amount / 1000:.1f}K ₽"
    else:
        return f"{amount:,.0f} ₽".replace(",", " ")


def format_date(date_str: str) -> str:
    """Красивое форматирование даты"""
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        now = datetime.now()

        if dt.date() == now.date():
            return f"Сегодня {dt.strftime('%H:%M')}"
        elif dt.date() == (now - timedelta(days=1)).date():
            return f"Вчера {dt.strftime('%H:%M')}"
        elif (now - dt).days < 7:
            days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
            return f"{days[dt.weekday()]} {dt.strftime('%H:%M')}"
        else:
            return dt.strftime('%d.%m.%Y %H:%M')
    except:
        return date_str


def create_progress_bar(value: float, max_value: float, width: int = 10) -> str:
    """Создает красивый прогресс-бар"""
    if max_value == 0:
        return "░" * width

    percentage = min(value / max_value, 1.0)
    filled = int(percentage * width)
    empty = width - filled

    bar = "█" * filled + "░" * empty
    return f"{bar} {percentage * 100:.0f}%"


def get_category_name(trans_type: str, category_code: str, user_id: int = None) -> str:
    """Возвращает название категории"""
    from database import db

    # Проверяем базовые категории
    from config import BASE_CATEGORIES
    for cat in BASE_CATEGORIES[trans_type]:
        if cat["code"] == category_code:
            return cat["name"]

    # Пользовательская категория
    if category_code.startswith("custom_"):
        try:
            cat_id = int(category_code.replace("custom_", ""))

            # Ищем категорию с указанным user_id или без него
            if user_id:
                # Ищем категорию конкретного пользователя
                categories = db.get_custom_categories_list(user_id)
            else:
                # Ищем во всех категориях
                # Нужно получить категорию из базы по ID
                from database import db
                db.cursor.execute('''
                    SELECT name, emoji, deleted FROM custom_categories 
                    WHERE id = ?
                ''', (cat_id,))
                result = db.cursor.fetchone()

                if result:
                    name, emoji, deleted = result
                    if deleted:
                        return f"🗑️ {name} (удалена)"
                    return f"{emoji} {name}"
                return "❌ Неизвестная категория"

            # Ищем в списке категорий пользователя
            for cat in categories:
                if cat[0] == cat_id:  # id на первой позиции
                    name, emoji = cat[1], cat[2]
                    deleted = cat[5] if len(cat) > 5 else 0
                    if deleted:
                        return f"🗑️ {name} (удалена)"
                    return f"{emoji} {name}"
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"Ошибка получения имени категории: {e}")
            pass

    return "❌ Неизвестная категория"


def format_deadline(date_str: str) -> str:
    """Форматирование дедлайна"""
    if not date_str:
        return "Не указан"

    try:
        from datetime import datetime
        deadline = datetime.strptime(date_str, '%Y-%m-%d')
        today = datetime.now().date()
        deadline_date = deadline.date()

        days_left = (deadline_date - today).days

        if days_left < 0:
            return f"⚠️ Просрочено на {-days_left} дн."
        elif days_left == 0:
            return "⏰ Сегодня!"
        elif days_left == 1:
            return "⏰ Завтра"
        elif days_left < 7:
            return f"⏰ Через {days_left} дн."
        elif days_left < 30:
            weeks = days_left // 7
            return f"📅 Через {weeks} нед."
        else:
            months = days_left // 30
            return f"📅 Через {months} мес."
    except:
        return date_str


def format_goal_progress(current: float, target: float) -> str:
    """Форматирование прогресса цели"""
    if target == 0:
        return "0%"

    percentage = (current / target) * 100
    progress_bar = create_progress_bar(current, target, 10)
    return f"{progress_bar} ({percentage:.1f}%)"


def format_priority(priority: int) -> str:
    """Форматирование приоритета"""
    if priority == 5:
        return "🔥 Высший"
    elif priority == 4:
        return "⭐ Высокий"
    elif priority == 3:
        return "📊 Средний"
    elif priority == 2:
        return "📝 Низкий"
    else:
        return "📋 Минимальный"


def format_debt_status(status: str) -> str:
    """Форматирование статуса долга"""
    if status == 'paid':
        return "✅ Погашен"
    elif status == 'cancelled':
        return "❌ Отменен"
    else:
        return "🟡 Активный"


def encode_custom_category(cat_id: int, name: str, emoji: str = "🏷") -> str:
    """Создает безопасный код для пользовательской категории"""
    return f"custom_{cat_id}"