import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Optional
import debt_goals
from config import TOKEN, LOGGING_CONFIG, EMOJIS, DEBT_TYPES, GOAL_STATUS
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes
)
from telegram.error import BadRequest

from config import TOKEN, LOGGING_CONFIG, EMOJIS
from database import db
from formatting import format_amount, format_date, get_category_name
import keyboards
import statistics

# Настройка логирования
logging.basicConfig(**LOGGING_CONFIG)
logger = logging.getLogger(__name__)

# Кэш для предотвращения двойных нажатий
click_cache = {}


# Вспомогательные функции
async def safe_edit_message(query, text: str, reply_markup=None, parse_mode="HTML"):
    """Безопасное редактирование сообщения"""
    try:
        await query.edit_message_text(
            text=text,
            reply_markup=reply_markup,
            parse_mode=parse_mode
        )
        return True
    except BadRequest as e:
        error_msg = str(e)
        if "Message is not modified" in error_msg:
            # Это не ошибка, просто сообщение не изменилось
            return True
        elif "Query is too old" in error_msg:
            logger.warning(f"Запрос устарел: {e}")
            return False
        elif "Message to edit not found" in error_msg:
            logger.warning(f"Сообщение для редактирования не найдено: {e}")
            return False
        else:
            logger.warning(f"Ошибка редактирования сообщения: {e}")
            return False
    except Exception as e:
        logger.error(f"Неожиданная ошибка редактирования: {e}")
        return False


async def safe_answer_callback(query):
    """Безопасный ответ на callback"""
    try:
        await query.answer()
        return True
    except Exception as e:
        logger.warning(f"Ошибка ответа на callback: {e}")
        return False


# Обработчики команд
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    user = update.effective_user

    # Обновляем статистику
    db.update_user_stats(user.id, '/start')

    welcome_text = f"""
✨ <b>ДОБРО ПОЖАЛОВАТЬ, {user.first_name}!</b> ✨

<b>Я — твой личный финансовый помощник 💰</b>

Помогу вести учёт доходов и расходов, контролировать бюджет и достигать финансовых целей.

📌 Основные возможности:
• Ведение учёта доходов и расходов
• Отслеживание бюджета по категориям
• История операций
• Статистика /недельные/месячные отчёты

🎯 Начнём управлять финансами вместе!

<b>Выберите действие: 👇</b>
"""

    await update.message.reply_text(
        welcome_text,
        reply_markup=keyboards.main_menu(),
        parse_mode="HTML"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    # Обновляем статистику
    db.update_user_stats(update.effective_user.id, '/help')

    help_text = """
💬 <b>ПОМОЩЬ ПО ИСПОЛЬЗОВАНИЮ</b>

<b>📋 Основные команды:</b>

/start - Главное меню
/help - Эта справка
/stats - Статистика бота (для админа)

<b>ℹ️ Как использовать:</b>

1. Добавляйте доходы и расходы
2. Выбирайте категории или создавайте свои
3. Анализируйте статистику
4. Управляйте историей операций

<b>⭐ Управление категориями:</b>

• Создание: При добавлении операции → "Добавить свою"
• Просмотр: "Мои категории" → все ваши категории
• Удаление: "Мои категории" → "Удалить категорию"

<b>🗑️ Удаление операций:</b>

1. Перейдите в "История операций"
2. Нажмите "Удалить операцию"
3. Введите ID операции
4. Подтвердите удаление

<b>💡 Советы:</b>

• Регулярно добавляйте операции
• Создавайте категории под свои нужды
• Анализируйте расходы по категориям
• Следите за балансом
"""

    await update.message.reply_text(
        help_text,
        reply_markup=keyboards.main_menu(),
        parse_mode="HTML"
    )


# Обработчик нажатий кнопок
async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик нажатий кнопок"""
    query = update.callback_query

    await safe_answer_callback(query)

    data = query.data
    user_id = query.from_user.id

    # Обновляем статистику
    db.update_user_stats(user_id)

    try:
        if data == "noop":
            return

        elif data == "back_main":
            welcome_text = f"""
<b>Я — твой личный финансовый помощник 💰</b>

Помогу вести учёт доходов и расходов, контролировать бюджет и достигать финансовых целей.

📌 Основные возможности:
• Ведение учёта доходов и расходов
• Отслеживание бюджета по категориям
• История операций
• Статистика/недельные/месячные отчёты
• ⭐ <b>Создание и управление своими категориями</b>

🎯 Начнём управлять финансами вместе!

<b>Выберите действие: 👇</b>
"""
            await safe_edit_message(
                query,
                welcome_text,
                keyboards.main_menu()
            )

        elif data == "add_income":
            context.user_data['action'] = 'income'
            await safe_edit_message(
                query,
                "💵 <b>Добавление дохода</b>\n\n"
                "💰 Введите сумму дохода:\n"
                "<i>Например: 50000 или 50,000</i>",
                keyboards.simple_back_menu()
            )

        elif data == "add_expense":
            context.user_data['action'] = 'expense'
            await safe_edit_message(
                query,
                "💳 <b>Добавление расхода</b>\n\n"
                "💸 Введите сумму расхода:\n"
                "<i>Например: 1500 или 1,500</i>",
                keyboards.simple_back_menu()
            )

        elif data == "stats_menu":
            await safe_edit_message(
                query,
                "📊 <b>Статистика</b>\n\nВыберите период:",
                keyboards.stats_menu()
            )

        elif data == "my_categories":
            all_cats = db.get_custom_categories_list(user_id)

            if not all_cats:
                text = "🏷️ <b>МОИ КАТЕГОРИИ</b>\n\n"
                text += "📭 У вас пока нет своих категорий\n\n"
                text += "Чтобы создать категорию:\n"
                text += "1. Добавьте доход или расход\n"
                text += "2. Выберите 'Добавить свою'\n"
                text += "3. Введите название категории"
            else:
                text = "🏷️ <b>МОИ КАТЕГОРИИ</b>\n\n"

                # Активные категории
                active_cats = [c for c in all_cats if not c[5]]

                if active_cats:
                    text += "<b>✅ ВАШИ КАТЕГОРИИ:</b>\n"
                    for cat in active_cats:
                        cat_id, name, emoji, typ, _, _ = cat
                        type_symbol = "📈" if typ == "income" else "📉"
                        text += f"• {type_symbol} {emoji} {name} (ID: {cat_id})\n"

                text += "\n<i>💡 Вы можете удалить ненужные категории</i>"

            await safe_edit_message(
                query,
                text,
                keyboards.my_categories_menu(user_id)
            )

        elif data.startswith("view_cat_"):
            try:
                cat_id = int(data.split("_")[2])
                categories = db.get_custom_categories_list(user_id)

                # Ищем категорию
                found = False
                for cat in categories:
                    if cat[0] == cat_id:  # id на первой позиции
                        cat_id, name, emoji, typ, _, deleted = cat
                        found = True
                        break

                if not found:
                    await safe_edit_message(
                        query,
                        "❌ Категория не найдена",
                        keyboards.my_categories_menu(user_id)
                    )
                    return

                type_name = "доходов" if typ == "income" else "расходов"
                status = "🗑️ УДАЛЕНА" if deleted else "✅ АКТИВНА"

                text = f"🏷️ <b>ИНФОРМАЦИЯ О КАТЕГОРИИ</b>\n\n"
                text += f"<b>Название:</b> {emoji} {name}\n"
                text += f"<b>Тип:</b> {type_name}\n"
                text += f"<b>ID:</b> <code>#{cat_id}</code>\n"
                text += f"<b>Статус:</b> {status}\n\n"

                # Считаем операции в этой категории
                cursor = db.cursor
                cursor.execute(
                    'SELECT COUNT(*), SUM(amount) FROM transactions WHERE user_id = ? AND category = ?',
                    (user_id, f'custom_{cat_id}')
                )
                count, total = cursor.fetchone()
                count = count or 0
                total = total or 0

                text += f"<b>Количество операций:</b> {count}\n"
                text += f"<b>Общая сумма:</b> <code>{format_amount(total)}</code>"

                keyboard_buttons = []
                if status == "✅ АКТИВНА":
                    keyboard_buttons.append([keyboards.InlineKeyboardButton("🗑️ Удалить эту категорию",
                                                                  callback_data=f"delete_cat_confirm_{cat_id}")])

                keyboard_buttons.append(
                    [keyboards.InlineKeyboardButton(f"{EMOJIS['actions']['back']} Назад", callback_data="my_categories")])

                await safe_edit_message(
                    query,
                    text,
                    keyboards.InlineKeyboardMarkup(keyboard_buttons)
                )
            except Exception as e:
                logger.error(f"Ошибка просмотра категории: {e}")
                await safe_edit_message(
                    query,
                    "❌ Ошибка при загрузке категории",
                    keyboards.my_categories_menu(user_id)
                )

        elif data == "delete_category_start":
            context.user_data['delete_category_mode'] = True
            await safe_edit_message(
                query,
                "🗑️ <b>УДАЛЕНИЕ КАТЕГОРИИ</b>\n\n"
                "Введите ID категории для удаления:\n"
                "<i>ID можно посмотреть в разделе 'Мои категории'</i>\n\n"
                "⚠️ <b>Внимание:</b> Операции с этой категорией останутся в истории.",
                keyboards.InlineKeyboardMarkup([
                    [InlineKeyboardButton(f"{EMOJIS['actions']['back']} НАЗАД", callback_data="my_categories")]
                ])
            )

        elif data.startswith("delete_cat_confirm_"):
            try:
                cat_id = int(data.split("_")[3])
                categories = db.get_custom_categories_list(user_id)

                # Ищем категорию
                found = False
                for cat in categories:
                    if cat[0] == cat_id:
                        cat_id, name, emoji, typ, _, deleted = cat
                        found = True
                        break

                if not found:
                    await safe_edit_message(
                        query,
                        "❌ Категория не найдена",
                        keyboards.my_categories_menu(user_id)
                    )
                    return

                if deleted:
                    await safe_edit_message(
                        query,
                        "⚠️ Категория уже удалена",
                        keyboards.my_categories_menu(user_id)
                    )
                    return

                type_name = "доходов" if typ == "income" else "расходов"

                text = f"🗑️ <b>ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ</b>\n\n"
                text += f"<b>Категория:</b> {emoji} {name}\n"
                text += f"<b>Тип:</b> {type_name}\n"
                text += f"<b>ID:</b> <code>#{cat_id}</code>\n\n"
                text += "<b>⚠️ Внимание!</b>\n"
                text += "Все операции с этой категорией останутся в истории.\n\n"
                text += "<b>Вы уверены, что хотите удалить эту категорию?</b>"

                await safe_edit_message(
                    query,
                    text,
                    keyboards.delete_category_confirmation_menu(cat_id)
                )
            except Exception as e:
                logger.error(f"Ошибка подтверждения удаления категории: {e}")
                await safe_edit_message(
                    query,
                    "❌ Ошибка при удалении категории",
                    keyboards.my_categories_menu(user_id)
                )

        elif data.startswith("delete_cat_execute_"):
            try:
                cat_id = int(data.split("_")[3])

                # Удаляем категорию
                if db.soft_delete_custom_category(cat_id, user_id):
                    # Получаем информацию о категории для сообщения
                    categories = db.get_custom_categories_list(user_id)
                    for cat in categories:
                        if cat[0] == cat_id:
                            _, name, emoji, _, _, _ = cat
                            await safe_edit_message(
                                query,
                                f"✅ <b>КАТЕГОРИЯ УДАЛЕНА</b>\n\n"
                                f"Категория <b>{emoji} {name}</b> успешно удалена.",
                                keyboards.my_categories_menu(user_id)
                            )
                            return

                    await safe_edit_message(
                        query,
                        "✅ Категория удалена",
                        keyboards.my_categories_menu(user_id)
                    )
                else:
                    await safe_edit_message(
                        query,
                        "❌ Не удалось удалить категорию",
                        keyboards.my_categories_menu(user_id)
                    )
            except Exception as e:
                logger.error(f"Ошибка выполнения удаления категории: {e}")
                await safe_edit_message(
                    query,
                    "❌ Ошибка при удалении категории",
                    keyboards.my_categories_menu(user_id)
                )

        elif data.startswith("history_show_"):
            try:
                page = int(data.split("_")[2])
            except:
                page = 0

            transactions = db.get_history(user_id, 5, page * 5)
            total_count = db.get_history_count(user_id)
            total_pages = (total_count + 5 - 1) // 5

            if not transactions:
                text = "📋 <b>История операций</b>\n\n"
                text += "📭 Операций пока нет\n"
                text += "Добавьте первую транзакцию!"

                await safe_edit_message(
                    query,
                    text,
                    keyboards.InlineKeyboardMarkup([
                        [InlineKeyboardButton("💵 Добавить доход", callback_data="add_income")],
                        [InlineKeyboardButton("💳 Добавить расход", callback_data="add_expense")],
                        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")]
                    ])
                )
                return

            text = f"📋 <b>История операций</b>\n\n"

            for trans_id, trans_type, amount, category_code, description, date_str in transactions:
                category_name = get_category_name(trans_type, category_code, user_id)

                if trans_type == 'income':
                    amount_display = f"<code>+{format_amount(amount)}</code>"
                    type_emoji = "🟢"
                else:
                    amount_display = f"<code>-{format_amount(amount)}</code>"
                    type_emoji = "🔴"

                text += f"{type_emoji} {amount_display}\n"
                text += f"   📅 {format_date(date_str)}\n"
                text += f"   📂 {category_name}\n"
                if description:
                    text += f"   📝 {description[:30]}{'...' if len(description) > 30 else ''}\n"
                text += f"   🔢 ID: <code>#{trans_id}</code>\n\n"

            await safe_edit_message(
                query,
                text,
                keyboards.history_navigation_menu(page, total_pages, user_id)
            )

        elif data == "history_delete":
            context.user_data['delete_mode'] = True
            await safe_edit_message(
                query,
                "🗑️ <b>Удаление операции</b>\n\n"
                "Введите ID операции для удаления:\n"
                "<i>ID можно посмотреть в истории операций</i>",
                keyboards.simple_back_menu()
            )


        elif data.startswith("delete_execute_"):
            try:
                trans_id = int(data.split("_")[2])
            except:
                await safe_edit_message(
                    query,
                    "❌ Неверный ID операции",
                    keyboards.back_to_main_menu()
                )
                return

            if db.delete_transaction(trans_id, user_id):
                await safe_edit_message(
                    query,
                    f"✅ <b>Операция удалена</b>\n\n"
                    f"Операция <code>#{trans_id}</code> успешно удалена.",
                    keyboards.back_to_main_menu()
                )
            else:
                await safe_edit_message(
                    query,
                    "❌ Не удалось удалить операцию\n\nВозможно, операция уже удалена или не существует.",
                    keyboards.back_to_main_menu()
                )

        elif data == "history_delete_all":
            # Получаем количество операций
            total_count = db.get_history_count(user_id)

            if total_count == 0:
                await safe_edit_message(
                    query,
                    "📭 <b>История операций пуста</b>\n\nНет операций для удаления.",
                    keyboards.history_navigation_menu(0, 1, user_id)
                )
                return

            text = f"🔥 <b>УДАЛЕНИЕ ВСЕХ ОПЕРАЦИЙ</b>\n\n"
            text += f"⚠️ <b>ВНИМАНИЕ! ЭТО ДЕЙСТВИЕ НЕОБРАТИМО!</b>\n\n"
            text += f"• Будет удалено: <b>{total_count} операций</b>\n"
            text += f"• Доходы и расходы будут обнулены\n"
            text += f"• Статистика сохранится\n"
            text += f"• Категории останутся\n\n"
            text += f"<b>Вы уверены, что хотите удалить ВСЕ операции?</b>"

            await safe_edit_message(
                query,
                text,
                keyboards.delete_all_confirmation_menu()
            )

        elif data == "delete_all_execute":
            # Удаляем все операции пользователя
            try:
                cursor = db.cursor

                # Получаем количество операций перед удалением
                total_count = db.get_history_count(user_id)

                # Удаляем все операции
                cursor.execute('DELETE FROM transactions WHERE user_id = ?', (user_id,))
                db.conn.commit()

                # Обновляем статистику
                db.update_user_stats(user_id)

                text = f"✅ <b>ВСЕ ОПЕРАЦИИ УДАЛЕНЫ</b>\n\n"
                text += f"• Удалено операций: <b>{total_count}</b>\n"
                text += f"• История очищена\n"
                text += f"• Можно начать с чистого листа\n\n"
                text += f"💡 <i>Для продолжения работы добавьте новую операцию</i>"

                await safe_edit_message(
                    query,
                    text,
                    keyboards.back_to_main_menu()
                )

            except Exception as e:
                logger.error(f"Ошибка удаления всех операций: {e}")
                await safe_edit_message(
                    query,
                    "❌ <b>Ошибка удаления операций</b>\n\nПопробуйте позже.",
                    keyboards.history_navigation_menu(0, 1, user_id)
                )

        elif data == "delete_old_execute":
            # Удаляем только старые операции (30+ дней)
            try:
                cursor = db.cursor

                # Получаем количество старых операций
                cursor.execute('''
                    SELECT COUNT(*) FROM transactions 
                    WHERE user_id = ? AND date < datetime('now', '-30 days')
                ''', (user_id,))
                old_count = cursor.fetchone()[0] or 0

                if old_count == 0:
                    await safe_edit_message(
                        query,
                        "📅 <b>Старых операций нет</b>\n\n"
                        "Нет операций старше 30 дней.",
                        keyboards.history_navigation_menu(0, 1, user_id)
                    )
                    return

                # Получаем общее количество операций
                total_count = db.get_history_count(user_id)

                # Удаляем старые операции
                cursor.execute('''
                    DELETE FROM transactions 
                    WHERE user_id = ? AND date < datetime('now', '-30 days')
                ''', (user_id,))
                db.conn.commit()

                # Обновляем статистику
                db.update_user_stats(user_id)

                remaining = total_count - old_count

                text = f"🗑️ <b>СТАРЫЕ ОПЕРАЦИИ УДАЛЕНЫ</b>\n\n"
                text += f"• Удалено операций: <b>{old_count}</b> (старше 30 дней)\n"
                text += f"• Осталось операций: <b>{remaining}</b>\n"
                text += f"• Сохранены свежие данные\n\n"
                text += f"💡 <i>История очищена от устаревших записей</i>"

                await safe_edit_message(
                    query,
                    text,
                    keyboards.history_navigation_menu(0, (remaining + 5 - 1) // 5 if remaining > 0 else 1, user_id)
                )

            except Exception as e:
                logger.error(f"Ошибка удаления старых операций: {e}")
                await safe_edit_message(
                    query,
                    "❌ <b>Ошибка удаления старых операций</b>\n\nПопробуйте позже.",
                    keyboards.history_navigation_menu(0, 1, user_id)
                )

        # Обработка меню долгов
        elif data == "debts_menu":
            await debt_goals.debts_menu_handler(update, context)

        elif data == "debts_summary":
            await debt_goals.debts_summary_handler(update, context)

        elif data == "debts_i_owe":
            await debt_goals.debts_list_handler(update, context, "i_owe")

        elif data == "debts_owe_me":
            await debt_goals.debts_list_handler(update, context, "owe_me")

        elif data == "add_debt":
            await debt_goals.add_debt_handler(update, context)

        elif data.startswith("debt_type_"):
            debt_type = data.replace("debt_type_", "")
            await debt_goals.debt_type_handler(update, context, debt_type)

        elif data.startswith("debt_view_"):
            try:
                debt_id = int(data.split("_")[2])
                await debt_goals.debt_view_handler(update, context, debt_id)
            except:
                await safe_edit_message(
                    query,
                    "❌ Неверный ID долга",
                    keyboards.debts_menu()
                )

        # Обработка меню целей
        elif data == "goals_menu":
            await debt_goals.goals_menu_handler(update, context)

        elif data == "goals_progress":
            await debt_goals.goals_progress_handler(update, context)

        elif data == "goals_active":
            await debt_goals.goals_list_handler(update, context, "active")

        elif data == "goals_completed":
            await debt_goals.goals_list_handler(update, context, "completed")

        elif data == "add_goal":
            await debt_goals.add_goal_handler(update, context)

        elif data.startswith("goal_view_"):
            try:
                goal_id = int(data.split("_")[2])
                await debt_goals.goal_view_handler(update, context, goal_id)
            except:
                await safe_edit_message(
                    query,
                    "❌ Неверный ID цели",
                    keyboards.goals_menu()
                )

        # Обработка статистики
        elif data.startswith("stats_"):
            period = data.replace("stats_", "")

            if period == "cats":
                from statistics import show_category_stats
                text = await show_category_stats(query, user_id)
                await safe_edit_message(
                    query,
                    text,
                    keyboards.stats_menu()
                )
            elif period in ["today", "week", "month", "year"]:
                from statistics import show_user_stats
                text = await show_user_stats(query, user_id, period)
                await safe_edit_message(
                    query,
                    text,
                    keyboards.stats_menu()
                )

        elif data == "settings":
            await safe_edit_message(
                query,
                "⚙️ <b>Настройки</b>\n\n"
                "Доступные настройки:\n"
                "• Уведомления\n"
                "• Категории\n"
                "• Экспорт данных\n\n"
                "<i>Скоро будет доступно</i>",
                keyboards.back_to_main_menu()
            )

        elif data.startswith("cat_"):
            parts = data.split("_")
            if len(parts) >= 4:
                trans_type = parts[1]
                category_code = parts[2]

                try:
                    amount = float(parts[3])
                except ValueError:
                    await safe_edit_message(
                        query,
                        "❌ Ошибка: неверный формат суммы",
                        keyboards.back_to_main_menu()
                    )
                    return

                # Если выбрана кнопка "Добавить свою"
                if category_code == "custom":
                    context.user_data['type'] = trans_type
                    context.user_data['amount'] = amount
                    context.user_data['step'] = 'custom_category_name'

                    type_name = "дохода" if trans_type == "income" else "расхода"
                    await safe_edit_message(
                        query,
                        f"🏷️ <b>Создание категории {type_name}</b>\n\n"
                        f"💰 Сумма: <code>{format_amount(amount)}</code>\n\n"
                        "Введите название новой категории:\n"
                        "<i>Например: Бензин, Кафе, Спортзал</i>",
                        keyboards.simple_back_menu()
                    )
                    return

                # Обычная или пользовательская категория
                context.user_data['type'] = trans_type
                context.user_data['category'] = category_code
                context.user_data['amount'] = amount
                context.user_data['step'] = 'description'

                category_name = get_category_name(trans_type, category_code, user_id)

                await safe_edit_message(
                    query,
                    f"📝 <b>Добавление {'дохода' if trans_type == 'income' else 'расхода'}</b>\n\n"
                    f"💰 Сумма: <code>{format_amount(amount)}</code>\n"
                    f"📂 Категория: {category_name}\n\n"
                    "Введите описание (или '-' для пропуска):",
                    keyboards.simple_back_menu()
                )

    except Exception as e:
        logger.error(f"Ошибка в button_click: {e}")
        try:
            await safe_edit_message(
                query,
                "❌ Произошла ошибка\n\nПопробуйте снова:",
                keyboards.main_menu()
            )
        except:
            pass


# Обработчик сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик сообщений"""
    user_id = update.effective_user.id
    text = update.message.text.strip()

    # Обновляем статистику
    db.update_user_stats(user_id)

    if not text:
        return

    # Проверяем режим удаления категории
    if context.user_data.get('delete_category_mode'):
        try:
            cat_id = int(text)
            categories = db.get_custom_categories_list(user_id)

            # Ищем категорию
            found = False
            for cat in categories:
                if cat[0] == cat_id:
                    cat_id, name, emoji, typ, _, deleted = cat
                    found = True
                    break

            if not found:
                await update.message.reply_text(
                    "❌ Категория не найдена\n\n"
                    "Введите корректный ID категории:",
                    reply_markup=keyboards.InlineKeyboardMarkup([
                        [InlineKeyboardButton(f"{EMOJIS['actions']['back']} НАЗАД", callback_data="my_categories")]
                    ])
                )
                return

            if deleted:
                await update.message.reply_text(
                    "⚠️ Категория уже удалена",
                    reply_markup=keyboards.my_categories_menu(user_id)
                )
                return

            type_name = "доходов" if typ == "income" else "расходов"

            text_info = f"🗑️ <b>ПОДТВЕРЖДЕНИЕ УДАЛЕНИЯ</b>\n\n"
            text_info += f"<b>Категория:</b> {emoji} {name}\n"
            text_info += f"<b>Тип:</b> {type_name}\n"
            text_info += f"<b>ID:</b> <code>#{cat_id}</code>\n\n"
            text_info += "<b>⚠️ Внимание!</b>\n"
            text_info += "Все операции с этой категорией останутся в истории.\n\n"
            text_info += "<b>Вы уверены, что хотите удалить эту категорию?</b>"

            await update.message.reply_text(
                text_info,
                reply_markup=keyboards.delete_category_confirmation_menu(cat_id),
                parse_mode="HTML"
            )

            context.user_data.pop('delete_category_mode', None)

        except ValueError:
            await update.message.reply_text(
                "❌ Неверный формат ID\n\n"
                "ID должен быть числом\n"
                "Введите ID категории:",
                reply_markup=keyboards.InlineKeyboardMarkup([
                    [InlineKeyboardButton(f"{EMOJIS['actions']['back']} НАЗАД", callback_data="my_categories")]
                ])
            )
        return

    # Проверяем режим удаления операции
    if context.user_data.get('delete_mode'):
        try:
            trans_id = int(text)
            transaction = db.get_transaction(trans_id, user_id)

            if not transaction:
                await update.message.reply_text(
                    "❌ Операция не найдена\n\n"
                    "Введите корректный ID операции:",
                    reply_markup=keyboards.simple_back_menu()
                )
                return

            trans_type, amount, category_code, description, date_str = transaction
            category_name = get_category_name(trans_type, category_code, user_id)

            text_info = f"🗑️ <b>Подтверждение удаления</b>\n\n"
            text_info += f"<b>ID:</b> <code>#{trans_id}</code>\n"
            text_info += f"<b>Тип:</b> {'Доход 💰' if trans_type == 'income' else 'Расход 💸'}\n"
            text_info += f"<b>Сумма:</b> <code>{format_amount(amount)}</code>\n"
            text_info += f"<b>Категория:</b> {category_name}\n"
            text_info += f"<b>Дата:</b> {format_date(date_str)}\n"
            if description:
                text_info += f"<b>Описание:</b> {description}\n"

            text_info += "\n<b>Вы уверены, что хотите удалить эту операцию?</b>"

            await update.message.reply_text(
                text_info,
                reply_markup=keyboards.delete_confirmation_menu(trans_id),
                parse_mode="HTML"
            )

            context.user_data.pop('delete_mode', None)

        except ValueError:
            await update.message.reply_text(
                "❌ Неверный формат ID\n\n"
                "ID должен быть числом\n"
                "Введите ID операции:",
                reply_markup=keyboards.simple_back_menu()
            )
        return

    # Определяем текущий шаг
    action = context.user_data.get('action')
    step = context.user_data.get('step')

    try:
        if action in ['income', 'expense'] and not step:
            # Обработка суммы дохода/расхода
            try:
                clean_text = text.replace(',', '.').replace(' ', '')
                amount = Decimal(clean_text)

                if amount <= 0:
                    await update.message.reply_text(
                        "❌ Сумма должна быть больше нуля!\n\nПопробуйте еще раз:",
                        reply_markup=keyboards.simple_back_menu()
                    )
                    return

                amount_float = float(amount)
                trans_type = action

                await update.message.reply_text(
                    f"💰 <b>Сумма:</b> <code>{format_amount(amount_float)}</code>\n\n"
                    "📂 Выберите категорию:",
                    reply_markup=keyboards.get_category_keyboard(user_id, trans_type, amount_float),
                    parse_mode="HTML"
                )

                context.user_data.pop('action', None)

            except InvalidOperation:
                await update.message.reply_text(
                    "❌ Неверный формат числа!\n\nПримеры: 1500, 1.500, 1,500.75",
                    reply_markup=keyboards.simple_back_menu()
                )

        # Обработка добавления долга
        elif step == 'debt_person':
            context.user_data['debt_person'] = text[:50]
            context.user_data['step'] = 'debt_amount'

            debt_type = context.user_data.get('debt_type')
            from config import DEBT_TYPES
            type_info = DEBT_TYPES[debt_type]

            await update.message.reply_text(
                f"{type_info['emoji']} <b>ДОБАВЛЕНИЕ ДОЛГА</b>\n\n"
                f"<b>Тип:</b> {type_info['name']}\n"
                f"<b>Кому/от кого:</b> {text[:50]}\n\n"
                f"Введите сумму долга:\n"
                f"<i>Например: 5000 или 5,000</i>",
                reply_markup=keyboards.simple_back_menu(),
                parse_mode="HTML"
            )

        elif step == 'debt_amount':
            try:
                clean_text = text.replace(',', '.').replace(' ', '')
                amount = Decimal(clean_text)

                if amount <= 0:
                    await update.message.reply_text(
                        "❌ Сумма должна быть больше нуля!\n\nПопробуйте еще раз:",
                        reply_markup=keyboards.simple_back_menu()
                    )
                    return

                context.user_data['debt_amount'] = float(amount)
                context.user_data['step'] = 'debt_description'

                debt_type = context.user_data.get('debt_type')
                type_info = DEBT_TYPES[debt_type]
                person = context.user_data.get('debt_person')

                await update.message.reply_text(
                    f"{type_info['emoji']} <b>ДОБАВЛЕНИЕ ДОЛГА</b>\n\n"
                    f"<b>Тип:</b> {type_info['name']}\n"
                    f"<b>Кому/от кого:</b> {person}\n"
                    f"<b>Сумма:</b> <code>{format_amount(float(amount))}</code>\n\n"
                    f"Введите описание (или '-' для пропуска):\n"
                    f"<i>Например: Займ на ремонт, Долг за услуги</i>",
                    reply_markup=keyboards.simple_back_menu(),
                    parse_mode="HTML"
                )

            except InvalidOperation:
                await update.message.reply_text(
                    "❌ Неверный формат числа!\n\nПримеры: 5000, 5.000, 5,000.75",
                    reply_markup=keyboards.simple_back_menu()
                )

        elif step == 'debt_description':
            description = None if text in ['-', '—', 'нет', 'no', 'без описания'] else text[:100]
            context.user_data['debt_description'] = description
            context.user_data['step'] = 'debt_date_due'

            await update.message.reply_text(
                "📅 <b>СРОК ВОЗВРАТА</b>\n\n"
                "Введите дату возврата (или '-' для пропуска):\n"
                "<i>Формат: ГГГГ-ММ-ДД\nНапример: 2024-12-31</i>",
                reply_markup=keyboards.simple_back_menu(),
                parse_mode="HTML"
            )

        elif step == 'debt_date_due':
            date_due = None if text in ['-', '—', 'нет', 'no', 'без срока'] else text

            # Проверяем формат даты
            if date_due:
                try:
                    datetime.strptime(date_due, '%Y-%m-%d')
                except ValueError:
                    await update.message.reply_text(
                        "❌ Неверный формат даты!\n\n"
                        "Используйте формат: ГГГГ-ММ-ДД\n"
                        "Например: 2024-12-31",
                        reply_markup=keyboards.simple_back_menu()
                    )
                    return

            # Сохраняем долг
            debt_type = context.user_data.get('debt_type')
            person = context.user_data.get('debt_person')
            amount = context.user_data.get('debt_amount')
            description = context.user_data.get('debt_description')

            debt_id = db.save_debt(user_id, debt_type, person, amount, description, date_due)

            if debt_id:
                type_info = DEBT_TYPES[debt_type]

                success_text = f"""
            ✅ <b>ДОЛГ УСПЕШНО СОХРАНЕН!</b>

            <b>Тип:</b> {type_info['name']}
            <b>Кому/от кого:</b> {person}
            <b>Сумма:</b> <code>{format_amount(amount)}</code>
            """

                if description:
                    success_text += f"<b>Описание:</b> {description}\n"

                if date_due:
                    success_text += f"<b>Срок возврата:</b> {date_due}\n"

                success_text += f"<b>ID:</b> <code>#{debt_id}</code>"

                await update.message.reply_text(
                    success_text,
                    reply_markup=keyboards.debts_menu(),
                    parse_mode="HTML"
                )
            else:
                await update.message.reply_text(
                    "❌ Ошибка сохранения долга",
                    reply_markup=keyboards.debts_menu()
                )

            # Очищаем контекст
            context.user_data.clear()

        # Обработка добавления цели
        elif step == 'goal_name':
            context.user_data['goal_name'] = text[:50]
            context.user_data['step'] = 'goal_amount'

            await update.message.reply_text(
                f"🎯 <b>ДОБАВЛЕНИЕ ЦЕЛИ</b>\n\n"
                f"<b>Название:</b> {text[:50]}\n\n"
                f"Введите целевую сумму:\n"
                f"<i>Например: 100000 или 100,000</i>",
                reply_markup=keyboards.simple_back_menu(),
                parse_mode="HTML"
            )

        elif step == 'goal_amount':
            try:
                clean_text = text.replace(',', '.').replace(' ', '')
                amount = Decimal(clean_text)

                if amount <= 0:
                    await update.message.reply_text(
                        "❌ Сумма должна быть больше нуля!\n\nПопробуйте еще раз:",
                        reply_markup=keyboards.simple_back_menu()
                    )
                    return

                context.user_data['goal_amount'] = float(amount)
                context.user_data['step'] = 'goal_description'

                name = context.user_data.get('goal_name')

                await update.message.reply_text(
                    f"🎯 <b>ДОБАВЛЕНИЕ ЦЕЛИ</b>\n\n"
                    f"<b>Название:</b> {name}\n"
                    f"<b>Целевая сумма:</b> <code>{format_amount(float(amount))}</code>\n\n"
                    f"Введите описание (или '-' для пропуска):\n"
                    f"<i>Например: Накопления на отпуск, Покупка автомобиля</i>",
                    reply_markup=keyboards.simple_back_menu(),
                    parse_mode="HTML"
                )

            except InvalidOperation:
                await update.message.reply_text(
                    "❌ Неверный формат числа!\n\nПримеры: 100000, 100.000, 100,000.75",
                    reply_markup=keyboards.simple_back_menu()
                )

        elif step == 'goal_description':
            description = None if text in ['-', '—', 'нет', 'no', 'без описания'] else text[:100]
            context.user_data['goal_description'] = description
            context.user_data['step'] = 'goal_deadline'

            await update.message.reply_text(
                "📅 <b>СРОК ЦЕЛИ</b>\n\n"
                "Введите срок выполнения (или '-' для пропуска):\n"
                "<i>Формат: ГГГГ-ММ-ДД\nНапример: 2024-12-31</i>",
                reply_markup=keyboards.simple_back_menu(),
                parse_mode="HTML"
            )

        elif step == 'goal_deadline':
            deadline = None if text in ['-', '—', 'нет', 'no', 'без срока'] else text

            # Проверяем формат даты
            if deadline:
                try:
                    datetime.strptime(deadline, '%Y-%m-%d')
                except ValueError:
                    await update.message.reply_text(
                        "❌ Неверный формат даты!\n\n"
                        "Используйте формат: ГГГГ-ММ-ДД\n"
                        "Например: 2024-12-31",
                        reply_markup=keyboards.simple_back_menu()
                    )
                    return

            context.user_data['goal_deadline'] = deadline
            context.user_data['step'] = 'goal_priority'

            await update.message.reply_text(
                "🔥 <b>ПРИОРИТЕТ ЦЕЛИ</b>\n\n"
                "Выберите приоритет цели:",
                reply_markup=keyboards.goal_priority_menu(),
                parse_mode="HTML"
            )

        # Обработка выбора приоритета (добавьте в button_click)
        # Найдите место в button_click и добавьте:

        elif data.startswith("goal_priority_"):
            try:
                priority = int(data.split("_")[2])
                context.user_data['goal_priority'] = priority

                # Сохраняем цель
                name = context.user_data.get('goal_name')
                amount = context.user_data.get('goal_amount')
                description = context.user_data.get('goal_description')
                deadline = context.user_data.get('goal_deadline')
                priority = context.user_data.get('goal_priority', 1)

                goal_id = db.save_goal(user_id, name, amount, description, deadline, None, priority)

                if goal_id:
                    success_text = f"""
            ✅ <b>ЦЕЛЬ УСПЕШНО СОХРАНЕНА!</b>

            <b>Название:</b> {name}
            <b>Целевая сумма:</b> <code>{format_amount(amount)}</code>
            <b>Приоритет:</b> {format_priority(priority)}
            """

                    if description:
                        success_text += f"<b>Описание:</b> {description}\n"

                    if deadline:
                        success_text += f"<b>Срок:</b> {deadline}\n"

                    success_text += f"<b>ID:</b> <code>#{goal_id}</code>\n\n"
                    success_text += f"🎯 <i>Теперь можно вносить средства на эту цель</i>"

                    await query.edit_message_text(
                        success_text,
                        reply_markup=keyboards.goals_menu(),
                        parse_mode="HTML"
                    )
                else:
                    await query.edit_message_text(
                        "❌ Ошибка сохранения цели",
                        reply_markup=keyboards.goals_menu()
                    )

                # Очищаем контекст
                context.user_data.clear()

            except Exception as e:
                logger.error(f"Ошибка сохранения цели: {e}")
                await query.edit_message_text(
                    "❌ Ошибка сохранения цели",
                    reply_markup=keyboards.goals_menu()
                )
            # Обработка суммы
            try:
                clean_text = text.replace(',', '.').replace(' ', '')
                amount = Decimal(clean_text)

                if amount <= 0:
                    await update.message.reply_text(
                        "❌ Сумма должна быть больше нуля!\n\nПопробуйте еще раз:",
                        reply_markup=keyboards.simple_back_menu()
                    )
                    return



                amount_float = float(amount)
                trans_type = action

                await update.message.reply_text(
                    f"💰 <b>Сумма:</b> <code>{format_amount(amount_float)}</code>\n\n"
                    "📂 Выберите категорию:",
                    reply_markup=keyboards.get_category_keyboard(user_id, trans_type, amount_float),
                    parse_mode="HTML"
                )

                context.user_data.pop('action', None)

            except InvalidOperation:
                await update.message.reply_text(
                    "❌ Неверный формат числа!\n\nПримеры: 1500, 1.500, 1,500.75",
                    reply_markup=keyboards.simple_back_menu()
                )

        elif step == 'custom_category_name':
            # Создание пользовательской категории
            trans_type = context.user_data.get('type')
            amount = context.user_data.get('amount')
            category_name = text[:30]  # Ограничиваем длину названия

            # Проверяем, не слишком ли много категорий (макс 10)
            custom_count = db.get_custom_categories_count(user_id, trans_type)
            if custom_count >= 10:
                await update.message.reply_text(
                    "⚠️ <b>Достигнут лимит категорий</b>\n\n"
                    "Можно создать не более 10 пользовательских категорий.\n"
                    "Удалите старые категории, чтобы добавить новые.",
                    reply_markup=keyboards.simple_back_menu()
                )
                return

            # Сохраняем категорию
            cat_id = db.save_custom_category(user_id, trans_type, category_name, "🏷")

            if cat_id:
                safe_code = f"custom_{cat_id}"

                # Сохраняем транзакцию с новой категорией
                context.user_data['category'] = safe_code
                context.user_data['step'] = 'description'

                await update.message.reply_text(
                    f"✅ <b>Категория создана!</b>\n\n"
                    f"🏷 <b>Название:</b> {category_name}\n"
                    f"💰 <b>Сумма:</b> <code>{format_amount(amount)}</code>\n\n"
                    "Введите описание (или '-' для пропуска):",
                    reply_markup=keyboards.simple_back_menu(),
                    parse_mode="HTML"
                )
            else:
                await update.message.reply_text(
                    "❌ Не удалось создать категорию\n\n"
                    "Попробуйте другое название:",
                    reply_markup=keyboards.simple_back_menu()
                )

        elif step == 'description':
            # Обработка описания
            description = None if text in ['-', '—', 'нет', 'no', 'без описания'] else text[:100]

            trans_type = context.user_data.get('type')
            category = context.user_data.get('category')
            amount = context.user_data.get('amount')

            if all([trans_type, category, amount]):
                trans_id = db.save_transaction(user_id, trans_type, amount, category, description)

                if trans_id:
                    category_name = get_category_name(trans_type, category, user_id)

                    success_text = f"""
🎉 <b>Операция успешно сохранена!</b>

<b>Тип:</b> {'Доход 💰' if trans_type == 'income' else 'Расход 💸'}
<b>Сумма:</b> <code>{format_amount(amount)}</code>
<b>Категория:</b> {category_name}
"""

                    if description:
                        success_text += f"<b>Описание:</b> {description}\n"

                    success_text += f"<b>ID:</b> <code>#{trans_id}</code>\n"
                    success_text += f"<b>Дата:</b> {datetime.now().strftime('%d.%m.%Y %H:%M')}"

                    keyboard = keyboards.after_operation_menu(trans_type)
                else:
                    success_text = "❌ Ошибка сохранения операции"
                    keyboard = keyboards.back_to_main_menu()

                await update.message.reply_text(
                    success_text,
                    reply_markup=keyboard,
                    parse_mode="HTML"
                )

            # Очищаем контекст
            context.user_data.clear()

        else:
            # Неизвестное сообщение
            await update.message.reply_text(
                "💎 <b>ФИНАНСОВЫЙ АССИСТЕНТ</b>\n\n"
                "Используйте меню для управления финансами 👇",
                reply_markup=keyboards.main_menu(),
                parse_mode="HTML"
            )

    except Exception as e:
        logger.error(f"Ошибка в handle_message: {e}")
        await update.message.reply_text(
            "❌ Произошла ошибка\n\nПопробуйте еще раз:",
            reply_markup=keyboards.main_menu()
        )


# Обработчик ошибок
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    error = context.error

    if isinstance(error, BadRequest) and "Message is not modified" in str(error):
        return

    logger.error(f"Необработанная ошибка: {error}")


# Главная функция
def main():
    print("=" * 60)
    print("💎 ФИНАНСОВЫЙ БОТ С КОРРЕКТНОЙ СТАТИСТИКОЙ")
    print("=" * 60)

    # Инициализируем статистику для существующих данных
    db.init_existing_stats()

    try:
        app = Application.builder().token(TOKEN).build()

        # Регистрируем обработчики
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("help", help_command))
        app.add_handler(CommandHandler("stats", statistics.admin_stats))
        app.add_handler(CallbackQueryHandler(button_click))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

        app.add_error_handler(error_handler)

        print("✅ Бот готов к работе!")
        print("📱 Напишите /start в Telegram")
        print("=" * 60)

        app.run_polling(allowed_updates=Update.ALL_TYPES)

    except KeyboardInterrupt:
        print("\n🛑 Бот остановлен")
    except Exception as e:
        print(f"\n❌ Ошибка: {e}")
    finally:
        db.close()
        print("\n📴 Соединение закрыто")


if __name__ == "__main__":
    main()