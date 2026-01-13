from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import EMOJIS
from database import db
from formatting import get_category_name


def main_menu() -> InlineKeyboardMarkup:
    """Главное меню"""
    keyboard = [
        [InlineKeyboardButton(f"💵 Добавить доход", callback_data="add_income")],
        [InlineKeyboardButton(f"💳 Добавить расход", callback_data="add_expense")],
        [InlineKeyboardButton(f"💰 Мои долги", callback_data="debts_menu")],
        [InlineKeyboardButton(f"🎯 Цели", callback_data="goals_menu")],
        [InlineKeyboardButton(f"📊 Статистика", callback_data="stats_menu")],
        [InlineKeyboardButton(f"📋 История операций", callback_data="history_show_0")],
        [InlineKeyboardButton(f"🏷️ Мои категории", callback_data="my_categories")],
        [InlineKeyboardButton(f"⚙️ Настройки", callback_data="settings")],
        [InlineKeyboardButton(f"📢️ ", callback_data="start")]]
    return InlineKeyboardMarkup(keyboard)

def debts_menu() -> InlineKeyboardMarkup:
    """Меню управления долгами"""
    keyboard = [
        [InlineKeyboardButton(f"📤 Я должен", callback_data="debts_i_owe")],
        [InlineKeyboardButton(f"📥 Мне должны", callback_data="debts_owe_me")],
        [InlineKeyboardButton(f"📊 Сводка по долгам", callback_data="debts_summary")],
        [InlineKeyboardButton(f"➕ Добавить долг", callback_data="add_debt")],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def debt_type_menu() -> InlineKeyboardMarkup:
    """Меню выбора типа долга"""
    keyboard = [
        [
            InlineKeyboardButton(f"📤 Я должен", callback_data="debt_type_i_owe"),
            InlineKeyboardButton(f"📥 Мне должны", callback_data="debt_type_owe_me")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['back']} Назад", callback_data="debts_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def debt_management_menu(debt_id: int) -> InlineKeyboardMarkup:
    """Меню управления конкретным долгом"""
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Погасить", callback_data=f"debt_pay_{debt_id}"),
            InlineKeyboardButton(f"❌ Отменить", callback_data=f"debt_cancel_{debt_id}")
        ],
        [
            InlineKeyboardButton(f"✏️ Изменить", callback_data=f"debt_edit_{debt_id}"),
            InlineKeyboardButton(f"🗑️ Удалить", callback_data=f"debt_delete_{debt_id}")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['back']} Назад", callback_data="debts_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def debt_confirmation_menu(debt_id: int, action: str) -> InlineKeyboardMarkup:
    """Меню подтверждения действий с долгом"""
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Подтвердить", callback_data=f"debt_{action}_confirm_{debt_id}"),
            InlineKeyboardButton(f"❌ Отмена", callback_data=f"debt_view_{debt_id}")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def goals_menu() -> InlineKeyboardMarkup:
    """Меню управления целями"""
    keyboard = [
        [InlineKeyboardButton(f"🎯 Активные цели", callback_data="goals_active")],
        [InlineKeyboardButton(f"✅ Выполненные цели", callback_data="goals_completed")],
        [InlineKeyboardButton(f"📊 Прогресс по целям", callback_data="goals_progress")],
        [InlineKeyboardButton(f"➕ Добавить цель", callback_data="add_goal")],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def goal_priority_menu() -> InlineKeyboardMarkup:
    """Меню выбора приоритета цели"""
    keyboard = [
        [InlineKeyboardButton(f"🔥 Высший (5)", callback_data="goal_priority_5")],
        [InlineKeyboardButton(f"⭐ Высокий (4)", callback_data="goal_priority_4")],
        [InlineKeyboardButton(f"📊 Средний (3)", callback_data="goal_priority_3")],
        [InlineKeyboardButton(f"📝 Низкий (2)", callback_data="goal_priority_2")],
        [InlineKeyboardButton(f"📋 Минимальный (1)", callback_data="goal_priority_1")],
        [InlineKeyboardButton(f"{EMOJIS['actions']['back']} Назад", callback_data="goals_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def goal_management_menu(goal_id: int) -> InlineKeyboardMarkup:
    """Меню управления конкретной целью"""
    keyboard = [
        [
            InlineKeyboardButton(f"💰 Внести", callback_data=f"goal_add_money_{goal_id}"),
            InlineKeyboardButton(f"✅ Выполнить", callback_data=f"goal_complete_{goal_id}")
        ],
        [
            InlineKeyboardButton(f"✏️ Изменить", callback_data=f"goal_edit_{goal_id}"),
            InlineKeyboardButton(f"🗑️ Удалить", callback_data=f"goal_delete_{goal_id}")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['back']} Назад", callback_data="goals_menu")]
    ]
    return InlineKeyboardMarkup(keyboard)

def goal_confirmation_menu(goal_id: int, action: str) -> InlineKeyboardMarkup:
    """Меню подтверждения действий с целью"""
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Подтвердить", callback_data=f"goal_{action}_confirm_{goal_id}"),
            InlineKeyboardButton(f"❌ Отмена", callback_data=f"goal_view_{goal_id}")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def back_to_main_menu() -> InlineKeyboardMarkup:
    """Меню с кнопкой назад"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} ГЛАВНОЕ МЕНЮ", callback_data="back_main")]
    ])


def simple_back_menu() -> InlineKeyboardMarkup:
    """Простое меню с кнопкой назад"""
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(f"{EMOJIS['actions']['back']} НАЗАД", callback_data="back_main")]
    ])


def stats_menu() -> InlineKeyboardMarkup:
    """Меню статистики"""
    keyboard = [
        [InlineKeyboardButton(f"🗓 Сегодня", callback_data="stats_today")],
        [InlineKeyboardButton(f"🗓 Неделя", callback_data="stats_week")],
        [InlineKeyboardButton(f"🗓 Месяц", callback_data="stats_month")],
        [InlineKeyboardButton(f"🗓 Год", callback_data="stats_year")],
        [InlineKeyboardButton(f"📈 По категориям", callback_data="stats_cats")],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)


def history_navigation_menu(page: int, total_pages: int, user_id: int = None) -> InlineKeyboardMarkup:
    """Меню навигации по истории с кнопкой удаления всех операций"""
    keyboard = []

    nav_buttons = []
    if page > 0:
        nav_buttons.append(InlineKeyboardButton("◀️ НАЗАД", callback_data=f"history_show_{page - 1}"))

    info_button = InlineKeyboardButton(f"📄 {page + 1}/{total_pages}", callback_data="noop")

    if page < total_pages - 1:
        nav_buttons.append(InlineKeyboardButton("ВПЕРЕД ▶️", callback_data=f"history_show_{page + 1}"))

    if nav_buttons:
        if len(nav_buttons) == 2:
            keyboard.append([nav_buttons[0], info_button, nav_buttons[1]])
        else:
            keyboard.append(nav_buttons + [info_button])
    else:
        keyboard.append([info_button])

    # Кнопки удаления
    keyboard.append([
        InlineKeyboardButton(f"🗑️ Удалить операцию", callback_data="history_delete"),
        InlineKeyboardButton(f"🔥 Удалить все", callback_data="history_delete_all")
    ])

    keyboard.append([InlineKeyboardButton(f"🔄 Обновить", callback_data=f"history_show_{page}")])
    keyboard.append([InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")])

    return InlineKeyboardMarkup(keyboard)

def delete_all_confirmation_menu() -> InlineKeyboardMarkup:
    """Меню подтверждения удаления всех операций"""
    keyboard = [
        [
            InlineKeyboardButton(f"🔥 ДА, УДАЛИТЬ ВСЁ", callback_data="delete_all_execute"),
            InlineKeyboardButton(f"❌ Отмена", callback_data="history_show_0")
        ],
        [
            InlineKeyboardButton(f"🗑️ Только старые (30+ дней)", callback_data="delete_old_execute"),
            InlineKeyboardButton(f"📊 Сохранить статистику", callback_data="history_show_0")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} ГЛАВНОЕ МЕНЮ", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)

def delete_confirmation_menu(trans_id: int) -> InlineKeyboardMarkup:
    """Меню подтверждения удаления"""
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Да, удалить", callback_data=f"delete_execute_{trans_id}"),
            InlineKeyboardButton(f"❌ Отмена", callback_data="history_show_0")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} ГЛАВНОЕ МЕНЮ", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_category_keyboard(user_id: int, trans_type: str, amount: float) -> InlineKeyboardMarkup:
    """Клавиатура категорий"""
    categories = db.get_categories_for_user(user_id, trans_type)
    keyboard = []

    for i in range(0, len(categories), 2):
        row = []
        for j in range(2):
            if i + j < len(categories):
                cat = categories[i + j]
                button_text = f"   {cat['name']}   "
                callback_data = f"cat_{trans_type}_{cat['code']}_{amount}"
                row.append(InlineKeyboardButton(
                    button_text,
                    callback_data=callback_data
                ))
        keyboard.append(row)

    keyboard.append([
        InlineKeyboardButton(
            f"   {EMOJIS['actions']['back']} НАЗАД   ",
            callback_data="back_main"
        )
    ])

    return InlineKeyboardMarkup(keyboard)


def after_operation_menu(trans_type: str) -> InlineKeyboardMarkup:
    """Меню после успешной операции"""
    keyboard = [
        [
            InlineKeyboardButton("➕ Ещё операции",
                                 callback_data="add_income" if trans_type == 'income' else "add_expense"),
            InlineKeyboardButton("📋 Статистика", callback_data="stats_menu")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} ГЛАВНОЕ МЕНЮ", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)


def my_categories_menu(user_id: int) -> InlineKeyboardMarkup:
    """Меню управления категориями"""
    keyboard = []

    # Получаем все категории пользователя
    all_cats = db.get_custom_categories_list(user_id)

    if not all_cats:
        keyboard.append([InlineKeyboardButton("📭 Категорий пока нет", callback_data="noop")])
    else:
        # Разделяем по типам и статусу
        active_income = []
        active_expense = []
        deleted_cats = []

        for cat in all_cats:
            cat_id, name, emoji, typ, _, deleted = cat
            if deleted:
                deleted_cats.append((cat_id, name, emoji, typ))
            elif typ == "income":
                active_income.append((cat_id, name, emoji))
            else:
                active_expense.append((cat_id, name, emoji))

        # Активные категории доходов
        if active_income:
            keyboard.append([InlineKeyboardButton("📈 АКТИВНЫЕ ДОХОДЫ:", callback_data="noop")])
            for cat_id, name, emoji in active_income:
                keyboard.append([
                    InlineKeyboardButton(f"{emoji} {name} (ID: {cat_id})", callback_data=f"view_cat_{cat_id}")
                ])
            keyboard.append([InlineKeyboardButton(" ", callback_data="noop")])

        # Активные категории расходов
        if active_expense:
            keyboard.append([InlineKeyboardButton("📉 АКТИВНЫЕ РАСХОДЫ:", callback_data="noop")])
            for cat_id, name, emoji in active_expense:
                keyboard.append([
                    InlineKeyboardButton(f"{emoji} {name} (ID: {cat_id})", callback_data=f"view_cat_{cat_id}")
                ])
            keyboard.append([InlineKeyboardButton(" ", callback_data="noop")])

        # Удаленные категории
        if deleted_cats:
            keyboard.append([InlineKeyboardButton("🗑️ УДАЛЕННЫЕ КАТЕГОРИИ:", callback_data="noop")])
            for cat_id, name, emoji, typ in deleted_cats:
                type_symbol = "📈" if typ == "income" else "📉"
                keyboard.append([
                    InlineKeyboardButton(f"{type_symbol} {name} (ID: {cat_id})", callback_data="noop")
                ])
            keyboard.append([InlineKeyboardButton(" ", callback_data="noop")])

    # Основные кнопки
    keyboard.append([InlineKeyboardButton("🗑️ Удалить категорию", callback_data="delete_category_start")])
    keyboard.append([InlineKeyboardButton("🔄 Обновить", callback_data="my_categories")])
    keyboard.append([InlineKeyboardButton(f"{EMOJIS['actions']['home']} Главное меню", callback_data="back_main")])

    return InlineKeyboardMarkup(keyboard)


def delete_category_confirmation_menu(cat_id: int) -> InlineKeyboardMarkup:
    """Меню подтверждения удаления категории"""
    keyboard = [
        [
            InlineKeyboardButton(f"✅ Да, удалить", callback_data=f"delete_cat_execute_{cat_id}"),
            InlineKeyboardButton(f"❌ Отмена", callback_data="my_categories")
        ],
        [InlineKeyboardButton(f"{EMOJIS['actions']['home']} ГЛАВНОЕ МЕНЮ", callback_data="back_main")]
    ]
    return InlineKeyboardMarkup(keyboard)