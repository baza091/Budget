"""Работа с базой данных SQLite."""
import sqlite3

from constants import (DB_NAME, DEFAULT_ACCOUNTS, DEFAULT_CATEGORIES,
                       EXPENSE, INCOME)


class Database:
    def __init__(self, path=DB_NAME):
        self.connection = sqlite3.connect(path)
        self.connection.execute('PRAGMA foreign_keys = ON')
        self._create_tables()
        self._fill_defaults()

    # ----- служебные методы -----

    def _query(self, sql, params=()):
        return self.connection.execute(sql, params).fetchall()

    def _execute(self, sql, params=()):
        with self.connection:
            cursor = self.connection.execute(sql, params)
        return cursor

    def _create_tables(self):
        self.connection.executescript(f'''
            CREATE TABLE IF NOT EXISTS accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                start_balance REAL NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS categories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                kind TEXT NOT NULL CHECK (kind IN ('{INCOME}', '{EXPENSE}'))
            );
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                amount REAL NOT NULL CHECK (amount > 0),
                category_id INTEGER NOT NULL REFERENCES categories (id),
                account_id INTEGER NOT NULL REFERENCES accounts (id),
                comment TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS budgets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                category_id INTEGER NOT NULL REFERENCES categories (id),
                month TEXT NOT NULL,
                limit_amount REAL NOT NULL CHECK (limit_amount > 0),
                UNIQUE (category_id, month)
            );
        ''')

    def _fill_defaults(self):
        if not self._query('SELECT id FROM categories LIMIT 1'):
            with self.connection:
                self.connection.executemany(
                    'INSERT INTO categories (name, kind) VALUES (?, ?)',
                    DEFAULT_CATEGORIES)
        if not self._query('SELECT id FROM accounts LIMIT 1'):
            with self.connection:
                self.connection.executemany(
                    'INSERT INTO accounts (name, start_balance) '
                    'VALUES (?, ?)', DEFAULT_ACCOUNTS)

    def close(self):
        self.connection.close()

    # ----- категории -----

    def get_categories(self, kind=None):
        """Список категорий (id, name, kind), можно по типу."""
        if kind is None:
            return self._query(
                'SELECT id, name, kind FROM categories '
                'ORDER BY kind DESC, name')
        return self._query(
            'SELECT id, name, kind FROM categories WHERE kind = ? '
            'ORDER BY name', (kind,))

    def add_category(self, name, kind):
        try:
            cursor = self._execute(
                'INSERT INTO categories (name, kind) VALUES (?, ?)',
                (name, kind))
        except sqlite3.IntegrityError:
            raise ValueError(f'Категория «{name}» уже существует') from None
        return cursor.lastrowid

    def get_or_create_category(self, name, kind):
        rows = self._query(
            'SELECT id, kind FROM categories WHERE name = ?', (name,))
        if not rows:
            return self.add_category(name, kind)
        category_id, existing_kind = rows[0]
        if existing_kind != kind:
            raise ValueError(
                f'категория «{name}» уже существует с другим типом')
        return category_id

    # ----- счета -----

    def get_accounts(self):
        return self._query(
            'SELECT id, name, start_balance FROM accounts ORDER BY name')

    def add_account(self, name, start_balance=0.0):
        try:
            cursor = self._execute(
                'INSERT INTO accounts (name, start_balance) VALUES (?, ?)',
                (name, start_balance))
        except sqlite3.IntegrityError:
            raise ValueError(f'Счёт «{name}» уже существует') from None
        return cursor.lastrowid

    def get_or_create_account(self, name):
        rows = self._query('SELECT id FROM accounts WHERE name = ?', (name,))
        if rows:
            return rows[0][0]
        return self.add_account(name)

    # ----- операции -----

    def add_transaction(self, date, amount, category_id, account_id,
                        comment=''):
        cursor = self._execute(
            'INSERT INTO transactions '
            '(date, amount, category_id, account_id, comment) '
            'VALUES (?, ?, ?, ?, ?)',
            (date, amount, category_id, account_id, comment))
        return cursor.lastrowid

    def update_transaction(self, transaction_id, date, amount, category_id,
                           account_id, comment=''):
        self._execute(
            'UPDATE transactions SET date = ?, amount = ?, '
            'category_id = ?, account_id = ?, comment = ? WHERE id = ?',
            (date, amount, category_id, account_id, comment, transaction_id))

    def delete_transaction(self, transaction_id):
        self._execute('DELETE FROM transactions WHERE id = ?',
                      (transaction_id,))

    def get_transaction(self, transaction_id):
        rows = self._query(
            'SELECT t.id, t.date, t.amount, t.category_id, t.account_id, '
            't.comment, c.kind FROM transactions t '
            'JOIN categories c ON c.id = t.category_id WHERE t.id = ?',
            (transaction_id,))
        return rows[0] if rows else None

    def get_transactions(self, date_from, date_to, category_id=None,
                         account_id=None, only_expenses=False):
        sql = (
            'SELECT t.id, t.date, c.name, c.kind, a.name, t.amount, '
            't.comment FROM transactions t '
            'JOIN categories c ON c.id = t.category_id '
            'JOIN accounts a ON a.id = t.account_id '
            'WHERE t.date BETWEEN ? AND ?')
        params = [date_from, date_to]
        if category_id is not None:
            sql += ' AND t.category_id = ?'
            params.append(category_id)
        if account_id is not None:
            sql += ' AND t.account_id = ?'
            params.append(account_id)
        if only_expenses:
            sql += ' AND c.kind = ?'
            params.append(EXPENSE)
        sql += ' ORDER BY t.date DESC, t.id DESC'
        return self._query(sql, params)

    # ----- баланс и суммы -----

    def _sum_by_kind(self, kind):
        rows = self._query(
            'SELECT COALESCE(SUM(t.amount), 0) FROM transactions t '
            'JOIN categories c ON c.id = t.category_id WHERE c.kind = ?',
            (kind,))
        return rows[0][0]

    def get_balance(self):
        start = self._query(
            'SELECT COALESCE(SUM(start_balance), 0) FROM accounts')[0][0]
        return start + self._sum_by_kind(INCOME) - self._sum_by_kind(EXPENSE)

    def get_totals_by_category(self, date_from, date_to):
        return self._query(
            'SELECT c.name, c.kind, SUM(t.amount) FROM transactions t '
            'JOIN categories c ON c.id = t.category_id '
            'WHERE t.date BETWEEN ? AND ? GROUP BY c.id '
            'ORDER BY c.kind DESC, SUM(t.amount) DESC',
            (date_from, date_to))

    # ----- лимиты -----

    def get_budget(self, category_id, month):
        rows = self._query(
            'SELECT limit_amount FROM budgets '
            'WHERE category_id = ? AND month = ?', (category_id, month))
        return rows[0][0] if rows else None

    def get_budgets(self, month):
        rows = self._query(
            'SELECT category_id, limit_amount FROM budgets WHERE month = ?',
            (month,))
        return dict(rows)

    def set_budget(self, category_id, month, limit_amount):
        if self.get_budget(category_id, month) is None:
            self._execute(
                'INSERT INTO budgets (category_id, month, limit_amount) '
                'VALUES (?, ?, ?)', (category_id, month, limit_amount))
        else:
            self._execute(
                'UPDATE budgets SET limit_amount = ? '
                'WHERE category_id = ? AND month = ?',
                (limit_amount, category_id, month))

    def delete_budget(self, category_id, month):
        self._execute(
            'DELETE FROM budgets WHERE category_id = ? AND month = ?',
            (category_id, month))

    def get_spent(self, category_id, month, exclude_id=None):
        sql = ('SELECT COALESCE(SUM(amount), 0) FROM transactions '
               'WHERE category_id = ? AND substr(date, 1, 7) = ?')
        params = [category_id, month]
        if exclude_id is not None:
            sql += ' AND id != ?'
            params.append(exclude_id)
        return self._query(sql, params)[0][0]

    def get_spent_by_category(self, month):
        rows = self._query(
            'SELECT t.category_id, SUM(t.amount) FROM transactions t '
            'JOIN categories c ON c.id = t.category_id '
            'WHERE c.kind = ? AND substr(t.date, 1, 7) = ? '
            'GROUP BY t.category_id', (EXPENSE, month))
        return dict(rows)
