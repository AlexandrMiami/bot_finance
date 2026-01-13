import logging
from datetime import datetime
from typing import Optional
from decimal import Decimal, InvalidOperation

from telegram import Update
from telegram.ext import ContextTypes

from database import db
from formatting import format_amount, format_date, format_deadline, format_goal_progress, format_priority, \
    format_debt_status
from config import EMOJIS, DEBT_TYPES, GOAL_STATUS
import keyboards

logger = logging.getLogger(__name__)


# ===== ОБРАБОТЧИКИ ДОЛГОВ =====

async def debts_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик меню долгов"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    text = "💰 <b>МОИ ДОЛГИ</b>\n\n"
    text += "Управляйте вашими долгами:\n"
    text += "• 📤 <b>Я должен</b> - ваши долги другим\n"
    text += "• 📥 <b>Мне должны</b> - долги других вам\n"
    text += "• 📊 <b>Сводка</b> - общая информация\n"
    text += "• ➕ <b>Добавить долг</b> - создать новую запись"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.debts_menu(),
        parse_mode="HTML"
    )


async def debts_summary_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик сводки по долгам"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    summary = db.get_debts_summary(user_id)

    text = "📊 <b>СВОДКА ПО ДОЛГАМ</b>\n\n"

    # Я должен
    text += f"<b>📤 Я должен:</b>\n"
    text += f"• Активных: <b>{summary['active_i_owe']}</b>\n"
    text += f"• Общая сумма: <code>{format_amount(summary['i_owe_total'])}</code>\n"
    if summary['overdue_i_owe'] > 0:
        text += f"• ⚠️ Просрочено: <b>{summary['overdue_i_owe']}</b>\n"
    text += "\n"

    # Мне должны
    text += f"<b>📥 Мне должны:</b>\n"
    text += f"• Активных: <b>{summary['active_owe_me']}</b>\n"
    text += f"• Общая сумма: <code>{format_amount(summary['owe_me_total'])}</code>\n"
    if summary['overdue_owe_me'] > 0:
        text += f"• ⚠️ Просрочено: <b>{summary['overdue_owe_me']}</b>\n"
    text += "\n"

    # Баланс
    balance = summary['balance']
    if balance > 0:
        text += f"<b>📈 Чистый баланс:</b> <code>+{format_amount(balance)}</code>\n"
        text += "<i>Вам должны больше, чем вы должны</i>\n"
    elif balance < 0:
        text += f"<b>📉 Чистый баланс:</b> <code>{format_amount(balance)}</code>\n"
        text += "<i>Вы должны больше, чем вам должны</i>\n"
    else:
        text += f"<b>⚖️ Чистый баланс:</b> <code>0 ₽</code>\n"
        text += "<i>Долги сбалансированы</i>\n"

    text += f"\n<i>Обновлено: {datetime.now().strftime('%H:%M')}</i>"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.debts_menu(),
        parse_mode="HTML"
    )


async def debts_list_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, debt_type: str):
    """Обработчик списка долгов по типу"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    debts = db.get_debts(user_id, debt_type, 'active')
    type_info = DEBT_TYPES[debt_type]

    if not debts:
        text = f"{type_info['emoji']} <b>{type_info['name'].upper()}</b>\n\n"
        text += f"📭 Нет активных долгов\n\n"
        text += f"Чтобы добавить долг, нажмите кнопку ниже"
    else:
        text = f"{type_info['emoji']} <b>{type_info['name'].upper()}</b>\n\n"

        total = sum(debt[3] for debt in debts)  # amount на 3 позиции

        text += f"<b>Всего:</b> <code>{format_amount(total)}</code>\n"
        text += f"<b>Количество:</b> {len(debts)}\n\n"

        for debt_id, _, person, amount, description, date_created, date_due, status in debts:
            text += f"<b>{type_info['emoji']} {person}</b>\n"
            text += f"<code>{format_amount(amount)}</code>\n"

            if date_due:
                days_left = format_deadline(date_due)
                text += f"📅 {days_left}\n"

            if description:
                text += f"📝 {description[:30]}{'...' if len(description) > 30 else ''}\n"

            text += f"🔢 ID: <code>#{debt_id}</code>\n\n"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.debts_menu(),
        parse_mode="HTML"
    )


async def add_debt_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик добавления долга"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    context.user_data['step'] = 'debt_type'

    text = "➕ <b>ДОБАВЛЕНИЕ ДОЛГА</b>\n\n"
    text += "Выберите тип долга:\n\n"
    text += "<b>📤 Я должен</b> - вы берете в долг у кого-то\n"
    text += "<b>📥 Мне должны</b> - кто-то берет у вас в долг"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.debt_type_menu(),
        parse_mode="HTML"
    )


async def debt_type_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, debt_type: str):
    """Обработчик выбора типа долга"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    context.user_data['debt_type'] = debt_type
    context.user_data['step'] = 'debt_person'

    type_info = DEBT_TYPES[debt_type]

    text = f"{type_info['emoji']} <b>ДОБАВЛЕНИЕ ДОЛГА</b>\n\n"
    text += f"Тип: <b>{type_info['name']}</b>\n\n"
    text += "Введите имя человека или организации:\n"
    text += "<i>Например: Иван, Магазин, Банк и т.д.</i>"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.simple_back_menu(),
        parse_mode="HTML"
    )


async def debt_view_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, debt_id: int):
    """Просмотр информации о долге"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    debt = db.get_debt(debt_id, user_id)

    if not debt:
        await query.edit_message_text(
            text="❌ Долг не найден",
            reply_markup=keyboards.debts_menu()
        )
        return

    debt_type, person, amount, description, date_created, date_due, status = debt
    type_info = DEBT_TYPES[debt_type]

    text = f"{type_info['emoji']} <b>ИНФОРМАЦИЯ О ДОЛГЕ</b>\n\n"
    text += f"<b>Тип:</b> {type_info['name']}\n"
    text += f"<b>Кому/от кого:</b> {person}\n"
    text += f"<b>Сумма:</b> <code>{format_amount(amount)}</code>\n"
    text += f"<b>Статус:</b> {format_debt_status(status)}\n"
    text += f"<b>Дата создания:</b> {format_date(date_created)}\n"

    if date_due:
        text += f"<b>Срок возврата:</b> {format_deadline(date_due)}\n"

    if description:
        text += f"<b>Описание:</b> {description}\n"

    text += f"<b>ID:</b> <code>#{debt_id}</code>"

    if status == 'active':
        await query.edit_message_text(
            text=text,
            reply_markup=keyboards.debt_management_menu(debt_id),
            parse_mode="HTML"
        )
    else:
        await query.edit_message_text(
            text=text,
            reply_markup=keyboards.debts_menu(),
            parse_mode="HTML"
        )


# ===== ОБРАБОТЧИКИ ЦЕЛЕЙ =====

async def goals_menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик меню целей"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    text = "🎯 <b>ФИНАНСОВЫЕ ЦЕЛИ</b>\n\n"
    text += "Управляйте вашими финансовыми целями:\n"
    text += "• 🎯 <b>Активные цели</b> - текущие цели\n"
    text += "• ✅ <b>Выполненные цели</b> - достигнутые цели\n"
    text += "• 📊 <b>Прогресс</b> - общий прогресс\n"
    text += "• ➕ <b>Добавить цель</b> - создать новую цель"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.goals_menu(),
        parse_mode="HTML"
    )


async def goals_progress_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик прогресса по целям"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    summary = db.get_goals_summary(user_id)

    text = "📊 <b>ПРОГРЕСС ПО ЦЕЛЯМ</b>\n\n"

    text += f"<b>Всего целей:</b> {summary['total_goals']}\n"
    text += f"• 🎯 Активных: {summary['active_goals']}\n"
    text += f"• ✅ Выполненных: {summary['completed_goals']}\n\n"

    if summary['total_target'] > 0:
        text += f"<b>Общая цель:</b> <code>{format_amount(summary['total_target'])}</code>\n"
        text += f"<b>Собрано:</b> <code>{format_amount(summary['total_current'])}</code>\n"
        text += f"<b>Прогресс:</b> {summary['progress_percentage']:.1f}%\n"
        text += f"{format_goal_progress(summary['total_current'], summary['total_target'])}\n\n"

    if summary['nearest_deadline']:
        text += f"<b>Ближайший срок:</b> {format_deadline(summary['nearest_deadline'])}\n"

    if summary['overdue_goals'] > 0:
        text += f"⚠️ <b>Просрочено целей:</b> {summary['overdue_goals']}\n"

    text += f"\n<i>Обновлено: {datetime.now().strftime('%H:%M')}</i>"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.goals_menu(),
        parse_mode="HTML"
    )


async def goals_list_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, status: str):
    """Обработчик списка целей по статусу"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    goals = db.get_goals(user_id, status)
    status_info = GOAL_STATUS[status]

    if not goals:
        text = f"{status_info['emoji']} <b>{status_info['name'].upper()} ЦЕЛИ</b>\n\n"
        text += f"📭 Нет целей с этим статусом\n\n"
        text += f"Чтобы добавить цель, нажмите кнопку ниже"
    else:
        text = f"{status_info['emoji']} <b>{status_info['name'].upper()} ЦЕЛИ</b>\n\n"

        for goal in goals:
            goal_id, name, target, current, description, date_created, deadline, status, category, priority = goal

            text += f"<b>🎯 {name}</b>\n"
            text += f"<code>{format_amount(current)} / {format_amount(target)}</code>\n"
            text += f"{format_goal_progress(current, target)}\n"

            if deadline:
                days_left = format_deadline(deadline)
                text += f"📅 {days_left}\n"

            if priority > 1:
                text += f"{format_priority(priority)}\n"

            text += f"🔢 ID: <code>#{goal_id}</code>\n\n"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.goals_menu(),
        parse_mode="HTML"
    )


async def add_goal_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик добавления цели"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    context.user_data['step'] = 'goal_name'

    text = "➕ <b>ДОБАВЛЕНИЕ ЦЕЛИ</b>\n\n"
    text += "Введите название цели:\n"
    text += "<i>Например: Новый ноутбук, Поездка на море, Накопления</i>"

    await query.edit_message_text(
        text=text,
        reply_markup=keyboards.simple_back_menu(),
        parse_mode="HTML"
    )


async def goal_view_handler(update: Update, context: ContextTypes.DEFAULT_TYPE, goal_id: int):
    """Просмотр информации о цели"""
    query = update.callback_query
    user_id = query.from_user.id

    db.update_user_stats(user_id)

    goal = db.get_goal(goal_id, user_id)

    if not goal:
        await query.edit_message_text(
            text="❌ Цель не найдена",
            reply_markup=keyboards.goals_menu()
        )
        return

    name, target, current, description, date_created, deadline, status, category, priority = goal
    status_info = GOAL_STATUS[status]

    text = f"🎯 <b>ИНФОРМАЦИЯ О ЦЕЛИ</b>\n\n"
    text += f"<b>Название:</b> {name}\n"
    text += f"<b>Цель:</b> <code>{format_amount(target)}</code>\n"
    text += f"<b>Собрано:</b> <code>{format_amount(current)}</code>\n"
    text += f"<b>Прогресс:</b> {format_goal_progress(current, target)}\n"
    text += f"<b>Статус:</b> {status_info['emoji']} {status_info['name']}\n"
    text += f"<b>Приоритет:</b> {format_priority(priority)}\n"
    text += f"<b>Дата создания:</b> {format_date(date_created)}\n"

    if deadline:
        text += f"<b>Срок:</b> {format_deadline(deadline)}\n"

    if category:
        text += f"<b>Категория:</b> {category}\n"

    if description:
        text += f"<b>Описание:</b> {description}\n"

    text += f"<b>ID:</b> <code>#{goal_id}</code>"

    if status == 'active':
        await query.edit_message_text(
            text=text,
            reply_markup=keyboards.goal_management_menu(goal_id),
            parse_mode="HTML"
        )
    else:
        await query.edit_message_text(
            text=text,
            reply_markup=keyboards.goals_menu(),
            parse_mode="HTML"
        )