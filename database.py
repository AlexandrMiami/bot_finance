import sqlite3
import logging
from datetime import datetime
from typing import Optional, Tuple, List, Dict
from config import DB_NAME

logger = logging.getLogger(__name__)


class Database:
    def __init__(self):
        self.conn = sqlite3.connect(DB_NAME, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.init_db()

    def init_db(self):
        """Инициализация базы данных"""
        # Таблица транзакций
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                type TEXT,
                amount REAL,
                category TEXT,
                description TEXT,
                date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Таблица пользовательских категорий
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS custom_categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                type TEXT,
                name TEXT,
                emoji TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                deleted INTEGER DEFAULT 0,
                UNIQUE(user_id, type, name)
            )
        ''')

        # Таблица статистики пользователей
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS bot_statistics (
                user_id INTEGER PRIMARY KEY,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                total_commands INTEGER DEFAULT 0,
                total_transactions INTEGER DEFAULT 0,
                last_command TEXT
            )
        ''')

        # Таблица ежедневной статистики
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS daily_stats (
                date DATE PRIMARY KEY,
                active_users INTEGER DEFAULT 0,
                new_users INTEGER DEFAULT 0,
                total_commands INTEGER DEFAULT 0,
                total_transactions INTEGER DEFAULT 0
            )
        ''')

        # Таблица долгов
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS debts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                type TEXT,  -- 'i_owe' (я должен) или 'owe_me' (мне должны)
                person TEXT,
                amount REAL,
                description TEXT,
                date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                date_due DATE,
                status TEXT DEFAULT 'active',  -- 'active', 'paid', 'cancelled'
                date_paid TIMESTAMP
            )
        ''')

        # Таблица финансовых целей
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS goals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT,
                target_amount REAL,
                current_amount REAL DEFAULT 0,
                description TEXT,
                date_created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                deadline DATE,
                status TEXT DEFAULT 'active',  -- 'active', 'completed', 'failed'
                category TEXT,
                priority INTEGER DEFAULT 1  -- 1-5, где 5 наивысший
            )
        ''')

        # Индексы
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_debts_user ON debts(user_id, status)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_debts_date ON debts(date_due)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_goals_user ON goals(user_id, status)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_goals_deadline ON goals(deadline)')

        # Индексы
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_user ON transactions(user_id)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_date ON transactions(date)')
        self.cursor.execute('CREATE INDEX IF NOT EXISTS idx_custom_cats ON custom_categories(user_id, type, deleted)')

        self.conn.commit()
        logger.info("База данных инициализирована")

    def update_user_stats(self, user_id: int, command: str = None):
        """Обновляет статистику пользователя"""
        try:
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            today = datetime.now().strftime('%Y-%m-%d')

            # Проверяем существование пользователя
            self.cursor.execute('SELECT 1 FROM bot_statistics WHERE user_id = ?', (user_id,))
            user_exists = self.cursor.fetchone()

            if user_exists:
                # Обновляем существующего пользователя
                if command:
                    self.cursor.execute('''
                        UPDATE bot_statistics 
                        SET last_seen = ?, 
                            total_commands = total_commands + 1,
                            last_command = ?
                        WHERE user_id = ?
                    ''', (now, command, user_id))
                else:
                    self.cursor.execute('''
                        UPDATE bot_statistics 
                        SET last_seen = ? 
                        WHERE user_id = ?
                    ''', (now, user_id))
            else:
                # Создаем нового пользователя
                if command:
                    self.cursor.execute('''
                        INSERT INTO bot_statistics 
                        (user_id, first_seen, last_seen, total_commands, last_command)
                        VALUES (?, ?, ?, 1, ?)
                    ''', (user_id, now, now, command))
                else:
                    self.cursor.execute('''
                        INSERT INTO bot_statistics 
                        (user_id, first_seen, last_seen)
                        VALUES (?, ?, ?)
                    ''', (user_id, now, now))

            # Обновляем количество транзакций
            self.cursor.execute('SELECT COUNT(*) FROM transactions WHERE user_id = ?', (user_id,))
            total_trans = self.cursor.fetchone()[0]
            self.cursor.execute('''
                UPDATE bot_statistics 
                SET total_transactions = ? 
                WHERE user_id = ?
            ''', (total_trans, user_id))

            # Обновляем ежедневную статистику
            self._update_daily_stats(today, command is not None)

            self.conn.commit()
            logger.debug(f"Статистика обновлена для пользователя {user_id}")
            return True

        except Exception as e:
            logger.error(f"Ошибка обновления статистики: {e}")
            self.conn.rollback()
            return False

    def _update_daily_stats(self, date: str, is_command: bool = False):
        """Обновляет ежедневную статистику"""
        try:
            # Получаем активных пользователей за день
            self.cursor.execute('''
                SELECT COUNT(DISTINCT user_id) 
                FROM bot_statistics 
                WHERE DATE(last_seen) = ?
            ''', (date,))
            active_users = self.cursor.fetchone()[0] or 0

            # Получаем новых пользователей за день
            self.cursor.execute('''
                SELECT COUNT(*) 
                FROM bot_statistics 
                WHERE DATE(first_seen) = ?
            ''', (date,))
            new_users = self.cursor.fetchone()[0] or 0

            # Получаем количество транзакций за день
            self.cursor.execute('''
                SELECT COUNT(*) 
                FROM transactions 
                WHERE DATE(date) = ?
            ''', (date,))
            total_transactions = self.cursor.fetchone()[0] or 0

            # Проверяем существование записи
            self.cursor.execute('SELECT 1 FROM daily_stats WHERE date = ?', (date,))
            exists = self.cursor.fetchone()

            if exists:
                # Обновляем существующую запись
                if is_command:
                    self.cursor.execute('''
                        UPDATE daily_stats 
                        SET active_users = ?,
                            new_users = ?,
                            total_commands = total_commands + 1,
                            total_transactions = ?
                        WHERE date = ?
                    ''', (active_users, new_users, total_transactions, date))
                else:
                    self.cursor.execute('''
                        UPDATE daily_stats 
                        SET active_users = ?,
                            new_users = ?,
                            total_transactions = ?
                        WHERE date = ?
                    ''', (active_users, new_users, total_transactions, date))
            else:
                # Создаем новую запись
                if is_command:
                    self.cursor.execute('''
                        INSERT INTO daily_stats 
                        (date, active_users, new_users, total_commands, total_transactions)
                        VALUES (?, ?, ?, 1, ?)
                    ''', (date, active_users, new_users, total_transactions))
                else:
                    self.cursor.execute('''
                        INSERT INTO daily_stats 
                        (date, active_users, new_users, total_transactions)
                        VALUES (?, ?, ?, ?)
                    ''', (date, active_users, new_users, total_transactions))

            return True

        except Exception as e:
            logger.error(f"Ошибка обновления ежедневной статистики: {e}")
            return False

    def init_existing_stats(self):
        """Инициализирует статистику для существующих данных"""
        try:
            # Находим всех пользователей, у которых есть транзакции
            self.cursor.execute('SELECT DISTINCT user_id FROM transactions')
            users = self.cursor.fetchall()

            for (user_id,) in users:
                # Получаем первую и последнюю активность
                self.cursor.execute('''
                    SELECT MIN(date), MAX(date), COUNT(*)
                    FROM transactions 
                    WHERE user_id = ?
                ''', (user_id,))
                result = self.cursor.fetchone()

                if result and result[0]:
                    first_date, last_date, trans_count = result

                    # Добавляем в статистику
                    self.cursor.execute('''
                        INSERT OR REPLACE INTO bot_statistics 
                        (user_id, first_seen, last_seen, total_transactions)
                        VALUES (?, ?, ?, ?)
                    ''', (user_id, first_date, last_date or first_date, trans_count))

            self.conn.commit()
            logger.info(f"Статистика инициализирована для {len(users)} пользователей")
            return True

        except Exception as e:
            logger.error(f"Ошибка инициализации статистики: {e}")
            return False

    def save_transaction(self, user_id: int, trans_type: str, amount: float,
                         category: str, description: Optional[str] = None) -> Optional[int]:
        """Сохраняет транзакцию"""
        try:
            self.cursor.execute('''
                INSERT INTO transactions (user_id, type, amount, category, description)
                VALUES (?, ?, ?, ?, ?)
            ''', (user_id, trans_type, amount, category, description))

            # Обновляем статистику
            self.update_user_stats(user_id)

            self.conn.commit()
            return self.cursor.lastrowid

        except Exception as e:
            logger.error(f"Ошибка сохранения транзакции: {e}")
            return None

    def delete_transaction(self, trans_id: int, user_id: int) -> bool:
        """Удаляет транзакцию"""
        try:
            self.cursor.execute('DELETE FROM transactions WHERE id = ? AND user_id = ?',
                                (trans_id, user_id))
            self.conn.commit()

            # Обновляем статистику
            self.update_user_stats(user_id)

            return self.cursor.rowcount > 0

        except Exception as e:
            logger.error(f"Ошибка удаления транзакции: {e}")
            return False

    def get_transaction(self, trans_id: int, user_id: int) -> Optional[Tuple]:
        """Получает информацию о транзакции"""
        try:
            self.cursor.execute('''
                SELECT type, amount, category, description, date 
                FROM transactions 
                WHERE id = ? AND user_id = ?
            ''', (trans_id, user_id))
            return self.cursor.fetchone()
        except Exception as e:
            logger.error(f"Ошибка получения транзакции: {e}")
            return None

    def get_stats(self, user_id: int, period: str = "all") -> tuple:
        """Получает статистику за период"""
        try:
            where = "WHERE user_id = ?"
            params = [user_id]

            if period == "today":
                where += " AND date >= date('now')"
            elif period == "week":
                where += " AND date >= date('now', '-7 days')"
            elif period == "month":
                where += " AND date >= date('now', '-30 days')"
            elif period == "year":
                where += " AND date >= date('now', '-365 days')"

            self.cursor.execute(f'SELECT COALESCE(SUM(amount), 0) FROM transactions {where} AND type = "income"',
                                params)
            income = self.cursor.fetchone()[0]

            self.cursor.execute(f'SELECT COALESCE(SUM(amount), 0) FROM transactions {where} AND type = "expense"',
                                params)
            expense = self.cursor.fetchone()[0]

            self.cursor.execute(f'SELECT COUNT(*) FROM transactions {where}', params)
            count = self.cursor.fetchone()[0]

            return income, expense, income - expense, count

        except Exception as e:
            logger.error(f"Ошибка получения статистики: {e}")
            return 0, 0, 0, 0

    def get_category_stats(self, user_id: int, period: str = "month") -> List[Tuple]:
        """Статистика по категориям"""
        try:
            where = "WHERE user_id = ?"
            params = [user_id]

            if period == "month":
                where += " AND date >= date('now', '-30 days')"

            # Доходы по категориям
            self.cursor.execute(f'''
                SELECT 'income' as type, category, SUM(amount) as total
                FROM transactions 
                {where} AND type = 'income'
                GROUP BY category
                ORDER BY total DESC
            ''', params)
            income_stats = self.cursor.fetchall()

            # Расходы по категориям
            self.cursor.execute(f'''
                SELECT 'expense' as type, category, SUM(amount) as total
                FROM transactions 
                {where} AND type = 'expense'
                GROUP BY category
                ORDER BY total DESC
            ''', params)
            expense_stats = self.cursor.fetchall()

            return income_stats + expense_stats

        except Exception as e:
            logger.error(f"Ошибка получения статистики по категориям: {e}")
            return []

    def get_history(self, user_id: int, limit: int = 5, offset: int = 0) -> List[Tuple]:
        """История транзакций с пагинацией"""
        try:
            self.cursor.execute('''
                SELECT id, type, amount, category, description, date
                FROM transactions 
                WHERE user_id = ? 
                ORDER BY date DESC 
                LIMIT ? OFFSET ?
            ''', (user_id, limit, offset))
            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка получения истории: {e}")
            return []

    def get_history_count(self, user_id: int) -> int:
        """Количество транзакций пользователя"""
        try:
            self.cursor.execute('SELECT COUNT(*) FROM transactions WHERE user_id = ?', (user_id,))
            return self.cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Ошибка получения количества транзакций: {e}")
            return 0

    def save_custom_category(self, user_id: int, trans_type: str, name: str, emoji: str = "🏷") -> Optional[int]:
        """Сохраняет пользовательскую категорию"""
        try:
            # Проверяем, нет ли уже такой категории
            self.cursor.execute('''
                SELECT id FROM custom_categories 
                WHERE user_id = ? AND type = ? AND name = ? AND deleted = 0
            ''', (user_id, trans_type, name))
            result = self.cursor.fetchone()

            if result:
                return result[0]

            # Создаем новую категорию
            self.cursor.execute('''
                INSERT INTO custom_categories (user_id, type, name, emoji)
                VALUES (?, ?, ?, ?)
            ''', (user_id, trans_type, name, emoji))
            self.conn.commit()
            return self.cursor.lastrowid

        except Exception as e:
            logger.error(f"Ошибка сохранения категории: {e}")
            return None

    def soft_delete_custom_category(self, cat_id: int, user_id: int) -> bool:
        """Мягкое удаление пользовательской категории"""
        try:
            self.cursor.execute('''
                UPDATE custom_categories 
                SET deleted = 1 
                WHERE id = ? AND user_id = ?
            ''', (cat_id, user_id))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка удаления категории: {e}")
            return False

    def get_custom_categories_list(self, user_id: int, trans_type: Optional[str] = None) -> List[Tuple]:
        """Получает список пользовательских категорий"""
        try:
            if trans_type:
                self.cursor.execute('''
                    SELECT id, name, emoji, type, created_at, deleted 
                    FROM custom_categories 
                    WHERE user_id = ? AND type = ? 
                    ORDER BY deleted, created_at
                ''', (user_id, trans_type))
            else:
                self.cursor.execute('''
                    SELECT id, name, emoji, type, created_at, deleted 
                    FROM custom_categories 
                    WHERE user_id = ? 
                    ORDER BY type, deleted, created_at
                ''', (user_id,))
            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка получения списка категорий: {e}")
            return []

    def get_categories_for_user(self, user_id: int, trans_type: str) -> List[Dict]:
        """Получает все категории для пользователя"""
        from config import BASE_CATEGORIES

        categories = BASE_CATEGORIES[trans_type].copy()

        # Получаем пользовательские категории
        custom_cats = self.get_custom_categories_list(user_id, trans_type)

        for cat_id, name, emoji, _, _, deleted in custom_cats:
            if not deleted:  # Только неудаленные
                safe_code = f"custom_{cat_id}"
                categories.append({
                    "name": f"{emoji} {name}",
                    "code": safe_code
                })

        return categories

    def get_custom_categories_count(self, user_id: int, trans_type: str) -> int:
        """Количество пользовательских категорий"""
        try:
            self.cursor.execute('''
                SELECT COUNT(*) 
                FROM custom_categories 
                WHERE user_id = ? AND type = ? AND deleted = 0
            ''', (user_id, trans_type))
            return self.cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"Ошибка получения количества категорий: {e}")
            return 0

    def get_admin_stats(self) -> Dict:
        """Получает статистику для администратора"""
        try:
            stats = {}

            # Общая статистика пользователей
            self.cursor.execute('SELECT COUNT(*) FROM bot_statistics')
            stats['total_users'] = self.cursor.fetchone()[0] or 0

            # Активные пользователи
            self.cursor.execute('''
                SELECT COUNT(*) FROM bot_statistics 
                WHERE last_seen >= datetime('now', '-30 days')
            ''')
            stats['active_users_30d'] = self.cursor.fetchone()[0] or 0

            self.cursor.execute('''
                SELECT COUNT(*) FROM bot_statistics 
                WHERE last_seen >= datetime('now', '-7 days')
            ''')
            stats['active_users_7d'] = self.cursor.fetchone()[0] or 0

            self.cursor.execute('''
                SELECT COUNT(*) FROM bot_statistics 
                WHERE last_seen >= datetime('now', '-1 days')
            ''')
            stats['active_users_1d'] = self.cursor.fetchone()[0] or 0

            # Общая активность
            self.cursor.execute('SELECT COUNT(*) FROM transactions')
            stats['total_transactions'] = self.cursor.fetchone()[0] or 0

            self.cursor.execute('SELECT SUM(total_commands) FROM bot_statistics')
            stats['total_commands'] = self.cursor.fetchone()[0] or 0

            # Новые пользователи за 7 дней
            self.cursor.execute('''
                SELECT date(first_seen), COUNT(*) 
                FROM bot_statistics 
                WHERE first_seen >= datetime('now', '-7 days')
                GROUP BY date(first_seen)
                ORDER BY date(first_seen) DESC
            ''')
            stats['new_users_by_day'] = self.cursor.fetchall()

            # Топ пользователей
            self.cursor.execute('''
                SELECT user_id, total_transactions, total_commands, last_seen
                FROM bot_statistics 
                ORDER BY total_transactions DESC 
                LIMIT 10
            ''')
            stats['top_users'] = self.cursor.fetchall()

            # Ежедневная статистика
            self.cursor.execute('''
                SELECT date, 
                       COALESCE(active_users, 0),
                       COALESCE(new_users, 0),
                       COALESCE(total_commands, 0),
                       COALESCE(total_transactions, 0)
                FROM daily_stats 
                ORDER BY date DESC 
                LIMIT 7
            ''')
            stats['daily_stats'] = self.cursor.fetchall()

            return stats

        except Exception as e:
            logger.error(f"Ошибка получения админской статистики: {e}")
            return {}

    # ===== ФУНКЦИИ ДЛЯ ДОЛГОВ =====

    def save_debt(self, user_id: int, debt_type: str, person: str, amount: float,
                  description: str = None, date_due: str = None) -> Optional[int]:
        """Сохраняет долг"""
        try:
            self.cursor.execute('''
                INSERT INTO debts (user_id, type, person, amount, description, date_due)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (user_id, debt_type, person, amount, description, date_due))
            self.conn.commit()
            return self.cursor.lastrowid
        except Exception as e:
            logger.error(f"Ошибка сохранения долга: {e}")
            return None

    def get_debts(self, user_id: int, debt_type: str = None, status: str = 'active') -> List[Tuple]:
        """Получает долги пользователя"""
        try:
            if debt_type:
                self.cursor.execute('''
                    SELECT id, type, person, amount, description, date_created, date_due, status
                    FROM debts 
                    WHERE user_id = ? AND type = ? AND status = ?
                    ORDER BY date_due ASC, date_created DESC
                ''', (user_id, debt_type, status))
            else:
                self.cursor.execute('''
                    SELECT id, type, person, amount, description, date_created, date_due, status
                    FROM debts 
                    WHERE user_id = ? AND status = ?
                    ORDER BY type, date_due ASC, date_created DESC
                ''', (user_id, status))
            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка получения долгов: {e}")
            return []

    def get_debt(self, debt_id: int, user_id: int) -> Optional[Tuple]:
        """Получает информацию о долге"""
        try:
            self.cursor.execute('''
                SELECT type, person, amount, description, date_created, date_due, status
                FROM debts 
                WHERE id = ? AND user_id = ?
            ''', (debt_id, user_id))
            return self.cursor.fetchone()
        except Exception as e:
            logger.error(f"Ошибка получения долга: {e}")
            return None

    def update_debt_status(self, debt_id: int, user_id: int, status: str) -> bool:
        """Обновляет статус долга"""
        try:
            if status == 'paid':
                self.cursor.execute('''
                    UPDATE debts 
                    SET status = ?, date_paid = CURRENT_TIMESTAMP
                    WHERE id = ? AND user_id = ?
                ''', (status, debt_id, user_id))
            else:
                self.cursor.execute('''
                    UPDATE debts 
                    SET status = ?
                    WHERE id = ? AND user_id = ?
                ''', (status, debt_id, user_id))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка обновления статуса долга: {e}")
            return False

    def delete_debt(self, debt_id: int, user_id: int) -> bool:
        """Удаляет долг"""
        try:
            self.cursor.execute('DELETE FROM debts WHERE id = ? AND user_id = ?',
                                (debt_id, user_id))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка удаления долга: {e}")
            return False

    def get_debts_summary(self, user_id: int) -> Dict:
        """Получает сводку по долгам"""
        try:
            summary = {
                'i_owe_total': 0,
                'owe_me_total': 0,
                'active_i_owe': 0,
                'active_owe_me': 0,
                'overdue_i_owe': 0,
                'overdue_owe_me': 0
            }

            # Суммы по типам
            self.cursor.execute('''
                SELECT type, SUM(amount), COUNT(*)
                FROM debts 
                WHERE user_id = ? AND status = 'active'
                GROUP BY type
            ''', (user_id,))

            for debt_type, total, count in self.cursor.fetchall():
                if debt_type == 'i_owe':
                    summary['i_owe_total'] = total or 0
                    summary['active_i_owe'] = count or 0
                else:
                    summary['owe_me_total'] = total or 0
                    summary['active_owe_me'] = count or 0

            # Просроченные
            self.cursor.execute('''
                SELECT type, COUNT(*)
                FROM debts 
                WHERE user_id = ? AND status = 'active' 
                AND date_due < date('now')
                GROUP BY type
            ''', (user_id,))

            for debt_type, count in self.cursor.fetchall():
                if debt_type == 'i_owe':
                    summary['overdue_i_owe'] = count or 0
                else:
                    summary['overdue_owe_me'] = count or 0

            summary['balance'] = summary['owe_me_total'] - summary['i_owe_total']
            return summary

        except Exception as e:
            logger.error(f"Ошибка получения сводки по долгам: {e}")
            return {}

    # ===== ФУНКЦИИ ДЛЯ ФИНАНСОВЫХ ЦЕЛЕЙ =====

    def save_goal(self, user_id: int, name: str, target_amount: float,
                  description: str = None, deadline: str = None,
                  category: str = None, priority: int = 1) -> Optional[int]:
        """Сохраняет финансовую цель"""
        try:
            self.cursor.execute('''
                INSERT INTO goals (user_id, name, target_amount, description, deadline, category, priority)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (user_id, name, target_amount, description, deadline, category, priority))
            self.conn.commit()
            return self.cursor.lastrowid
        except Exception as e:
            logger.error(f"Ошибка сохранения цели: {e}")
            return None

    def get_goals(self, user_id: int, status: str = None) -> List[Tuple]:
        """Получает цели пользователя"""
        try:
            if status:
                self.cursor.execute('''
                    SELECT id, name, target_amount, current_amount, description, 
                           date_created, deadline, status, category, priority
                    FROM goals 
                    WHERE user_id = ? AND status = ?
                    ORDER BY 
                        CASE status 
                            WHEN 'active' THEN 1
                            WHEN 'completed' THEN 2
                            ELSE 3
                        END,
                        priority DESC,
                        deadline ASC
                ''', (user_id, status))
            else:
                self.cursor.execute('''
                    SELECT id, name, target_amount, current_amount, description, 
                           date_created, deadline, status, category, priority
                    FROM goals 
                    WHERE user_id = ?
                    ORDER BY 
                        CASE status 
                            WHEN 'active' THEN 1
                            WHEN 'completed' THEN 2
                            ELSE 3
                        END,
                        priority DESC,
                        deadline ASC
                ''', (user_id,))
            return self.cursor.fetchall()
        except Exception as e:
            logger.error(f"Ошибка получения целей: {e}")
            return []

    def get_goal(self, goal_id: int, user_id: int) -> Optional[Tuple]:
        """Получает информацию о цели"""
        try:
            self.cursor.execute('''
                SELECT name, target_amount, current_amount, description, 
                       date_created, deadline, status, category, priority
                FROM goals 
                WHERE id = ? AND user_id = ?
            ''', (goal_id, user_id))
            return self.cursor.fetchone()
        except Exception as e:
            logger.error(f"Ошибка получения цели: {e}")
            return None

    def update_goal_progress(self, goal_id: int, user_id: int, amount: float) -> bool:
        """Обновляет прогресс цели"""
        try:
            self.cursor.execute('''
                UPDATE goals 
                SET current_amount = current_amount + ?
                WHERE id = ? AND user_id = ?
            ''', (amount, goal_id, user_id))

            # Проверяем, достигнута ли цель
            self.cursor.execute('''
                UPDATE goals 
                SET status = 'completed'
                WHERE id = ? AND user_id = ? 
                AND current_amount >= target_amount
                AND status = 'active'
            ''', (goal_id, user_id))

            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка обновления прогресса цели: {e}")
            return False

    def update_goal_status(self, goal_id: int, user_id: int, status: str) -> bool:
        """Обновляет статус цели"""
        try:
            self.cursor.execute('''
                UPDATE goals 
                SET status = ?
                WHERE id = ? AND user_id = ?
            ''', (status, goal_id, user_id))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка обновления статуса цели: {e}")
            return False

    def delete_goal(self, goal_id: int, user_id: int) -> bool:
        """Удаляет цель"""
        try:
            self.cursor.execute('DELETE FROM goals WHERE id = ? AND user_id = ?',
                                (goal_id, user_id))
            self.conn.commit()
            return self.cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка удаления цели: {e}")
            return False

    def get_goals_summary(self, user_id: int) -> Dict:
        """Получает сводку по целям"""
        try:
            summary = {
                'total_goals': 0,
                'active_goals': 0,
                'completed_goals': 0,
                'total_target': 0,
                'total_current': 0,
                'nearest_deadline': None,
                'overdue_goals': 0
            }

            # Общая статистика
            self.cursor.execute('''
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN status = 'active' THEN 1 ELSE 0 END) as active,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed,
                    SUM(target_amount) as total_target,
                    SUM(current_amount) as total_current
                FROM goals 
                WHERE user_id = ?
            ''', (user_id,))

            result = self.cursor.fetchone()
            if result:
                summary['total_goals'] = result[0] or 0
                summary['active_goals'] = result[1] or 0
                summary['completed_goals'] = result[2] or 0
                summary['total_target'] = result[3] or 0
                summary['total_current'] = result[4] or 0

            # Ближайший дедлайн
            self.cursor.execute('''
                SELECT deadline 
                FROM goals 
                WHERE user_id = ? AND status = 'active' AND deadline IS NOT NULL
                ORDER BY deadline ASC 
                LIMIT 1
            ''', (user_id,))

            result = self.cursor.fetchone()
            if result:
                summary['nearest_deadline'] = result[0]

            # Просроченные цели
            self.cursor.execute('''
                SELECT COUNT(*) 
                FROM goals 
                WHERE user_id = ? AND status = 'active' 
                AND deadline < date('now')
            ''', (user_id,))

            result = self.cursor.fetchone()
            summary['overdue_goals'] = result[0] or 0

            if summary['total_target'] > 0:
                summary['progress_percentage'] = (summary['total_current'] / summary['total_target']) * 100
            else:
                summary['progress_percentage'] = 0

            return summary

        except Exception as e:
            logger.error(f"Ошибка получения сводки по целям: {e}")
            return {}


    def close(self):
        """Закрывает соединение с базой данных"""
        self.conn.close()


# Создаем глобальный экземпляр базы данных
db = Database()