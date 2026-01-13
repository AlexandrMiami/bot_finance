from datetime import datetime
from telegram import Update
from telegram.ext import ContextTypes
from config import ADMIN_ID
from database import db
from formatting import format_amount, create_progress_bar, get_category_name
import keyboards


async def admin_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает статистику бота (только для админа)"""
    user_id = update.effective_user.id

    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ Эта команда только для администратора")
        return

    # Обновляем статистику
    db.update_user_stats(user_id, '/stats')

    try:
        stats = db.get_admin_stats()

        if not stats:
            await update.message.reply_text("❌ Нет данных статистики")
            return

        # Формируем отчет
        stats_text = f"""
📊 <b>СТАТИСТИКА БОТА</b>

👥 <b>ПОЛЬЗОВАТЕЛИ:</b>
• Всего пользователей: <b>{stats['total_users']}</b>
• Активных за 30 дней: <b>{stats['active_users_30d']}</b>
• Активных за 7 дней: <b>{stats['active_users_7d']}</b>
• Активных за 24 часа: <b>{stats['active_users_1d']}</b>

📈 <b>АКТИВНОСТЬ:</b>
• Всего операций: <b>{stats['total_transactions']}</b>
• Всего команд: <b>{stats['total_commands']}</b>
"""

        if stats['total_users'] > 0:
            avg_transactions = stats['total_transactions'] / stats['total_users']
            stats_text += f"• Среднее на пользователя: <b>{avg_transactions:.1f}</b> операций\n"
        else:
            stats_text += "• Среднее на пользователя: <b>0.0</b> операций\n"

        stats_text += f"\n📅 <b>НОВЫЕ ПОЛЬЗОВАТЕЛИ (7 дней):</b>\n"

        if stats['new_users_by_day']:
            for date_str, count in stats['new_users_by_day']:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    stats_text += f"• {date_obj.strftime('%d.%m')}: <b>{count}</b> чел.\n"
                except:
                    stats_text += f"• {date_str}: <b>{count}</b> чел.\n"
        else:
            stats_text += "• Нет новых пользователей\n"

        stats_text += f"\n🏆 <b>ТОП-5 ПОЛЬЗОВАТЕЛЕЙ:</b>\n"
        if stats['top_users']:
            for i, (uid, trans, cmds, last_seen) in enumerate(stats['top_users'][:5], 1):
                try:
                    last_seen_date = datetime.strptime(last_seen, '%Y-%m-%d %H:%M:%S')
                    days_ago = (datetime.now() - last_seen_date).days
                    stats_text += f"{i}. ID{uid}: {trans} опер., {cmds} команд, был {days_ago} дн. назад\n"
                except:
                    stats_text += f"{i}. ID{uid}: {trans} опер., {cmds} команд\n"
        else:
            stats_text += "• Нет данных\n"

        stats_text += f"\n📋 <b>ПОСЛЕДНИЕ 7 ДНЕЙ:</b>\n"
        if stats['daily_stats']:
            for date_str, active, new, cmds, trans in stats['daily_stats']:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    stats_text += f"• {date_obj.strftime('%d.%m')}: 👥{active} (+{new}) | 📊{trans} | ⚡{cmds}\n"
                except:
                    stats_text += f"• {date_str}: 👥{active} (+{new}) | 📊{trans} | ⚡{cmds}\n"
        else:
            stats_text += "• Нет данных\n"

        stats_text += f"\n⏰ <b>ОБНОВЛЕНО:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}"

        await update.message.reply_text(stats_text, parse_mode="HTML")

    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Ошибка статистики: {e}")
        await update.message.reply_text("❌ Ошибка получения статистики")


async def show_user_stats(query, user_id: int, period: str):
    """Показывает статистику пользователя за период"""
    from formatting import format_amount

    db.update_user_stats(user_id)

    period_names = {
        "today": "за сегодня",
        "week": "за неделю",
        "month": "за месяц",
        "year": "за год",
        "all": "за всё время"
    }

    income, expense, balance, count = db.get_stats(user_id, period)

    text = f"""
📊 <b>Статистика {period_names.get(period, '').upper()}</b>

<b>📈 Доходы:</b> <code>{format_amount(income)}</code>

<b>📉 Расходы:</b> <code>{format_amount(expense)}</code>

<b>💰 Баланс:</b> <code>{format_amount(balance)}</code>

<b>📋 Количество операций:</b> {count}

<i>Обновлено: {datetime.now().strftime('%H:%M')}</i>
"""

    return text


async def show_category_stats(query, user_id: int):
    """Показывает статистику по категориям"""
    from formatting import format_amount, create_progress_bar, get_category_name

    db.update_user_stats(user_id)

    cat_stats = db.get_category_stats(user_id)

    if not cat_stats:
        text = "📈 <b>Статистика по категориям</b>\n\n"
        text += "📭 Нет данных за последний месяц\n"
    else:
        text = "📈 <b>Статистика по категориям</b>\n\n"

        # Группируем по типам
        income_stats = [(cat, amount) for typ, cat, amount in cat_stats if typ == 'income']
        expense_stats = [(cat, amount) for typ, cat, amount in cat_stats if typ == 'expense']

        # Доходы
        if income_stats:
            text += "<b>📈 Доходы:</b>\n\n"
            max_income = max(amount for _, amount in income_stats) if income_stats else 0
            for category_code, amount in income_stats:
                category_name = get_category_name('income', category_code, user_id)
                text += f"{category_name}\n"
                text += f"<code>{format_amount(amount)}</code>\n"
                text += f"{create_progress_bar(amount, max_income)}\n\n"

        # Расходы
        if expense_stats:
            text += "<b>📉 Расходы:</b>\n\n"
            max_expense = max(amount for _, amount in expense_stats) if expense_stats else 0
            for category_code, amount in expense_stats:
                category_name = get_category_name('expense', category_code, user_id)
                text += f"{category_name}\n"
                text += f"<code>{format_amount(amount)}</code>\n"
                text += f"{create_progress_bar(amount, max_expense)}\n\n"

    return text