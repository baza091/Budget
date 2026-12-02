"""Константы приложения MyBudget."""

APP_NAME = 'MyBudget'
APP_TITLE = 'MyBudget — Мой бюджет'
SETTINGS_ORG = 'MyBudget'

DB_NAME = 'finance.db'
RESOURCES_DIR = 'resources'

# Форматы дат: для хранения в БД и для показа пользователю
QT_DATE_FORMAT = 'yyyy-MM-dd'
QT_MONTH_FORMAT = 'yyyy-MM'
DISPLAY_DATE_FORMAT = 'dd.MM.yyyy'
DISPLAY_MONTH_FORMAT = 'MM.yyyy'
PY_DATE_FORMAT = '%Y-%m-%d'

# Типы категорий
INCOME = 'income'
EXPENSE = 'expense'
KIND_NAMES = {INCOME: 'Доход', EXPENSE: 'Расход'}

# Цвета
INCOME_COLOR = '#2e7d32'
EXPENSE_COLOR = '#c62828'
OK_COLOR = '#43a047'
WARNING_COLOR = '#fb8c00'
DANGER_COLOR = '#e53935'

# Суммы и лимиты
CURRENCY = '₽'
MIN_AMOUNT = 0.01
MAX_AMOUNT = 1_000_000_000.0
DEFAULT_THRESHOLD = 80
MIN_THRESHOLD = 10
MAX_THRESHOLD = 100

# Файлы
CSV_DELIMITER = ';'
CSV_ENCODING = 'utf-8-sig'
CSV_HEADER = ['date', 'type', 'amount', 'category', 'account', 'comment']
CSV_REQUIRED = ['date', 'type', 'amount', 'category']
MAX_SHOWN_ERRORS = 10

# Размеры окон
MAIN_WINDOW_SIZE = (1000, 640)
BUDGET_WINDOW_SIZE = (860, 520)
REPORTS_WINDOW_SIZE = (980, 600)
LOGO_SIZE = 40

# Справочники, которые создаются при первом запуске
DEFAULT_CATEGORIES = [
    ('Зарплата', INCOME),
    ('Подработка', INCOME),
    ('Подарки', INCOME),
    ('Продукты', EXPENSE),
    ('Транспорт', EXPENSE),
    ('Кафе и рестораны', EXPENSE),
    ('Развлечения', EXPENSE),
    ('Здоровье', EXPENSE),
    ('Одежда', EXPENSE),
    ('Связь и интернет', EXPENSE),
    ('Учёба', EXPENSE),
    ('Прочее', EXPENSE),
]
DEFAULT_ACCOUNTS = [
    ('Наличные', 0.0),
    ('Карта', 0.0),
]
