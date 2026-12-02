"""Вспомогательные функции: пути, даты, суммы, настройки."""
import os
import sys

from PyQt6.QtCore import QDate, QSettings

from constants import (APP_NAME, CURRENCY, DEFAULT_THRESHOLD,
                       DISPLAY_DATE_FORMAT, MAX_THRESHOLD, MIN_THRESHOLD,
                       QT_DATE_FORMAT, QT_MONTH_FORMAT, RESOURCES_DIR,
                       SETTINGS_ORG)


def app_dir():
    """Папка приложения: рядом с ней лежит файл базы данных.

    Из исходников это папка проекта, из exe — папка с exe-файлом.
    """
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def resource_path(name):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, RESOURCES_DIR, name)


def format_money(amount):
    """Форматирует сумму: 1234.5 -> '1 234.50 ₽'."""
    text = f'{amount:,.2f}'.replace(',', ' ')
    return f'{text} {CURRENCY}'


def get_threshold():
    settings = QSettings(SETTINGS_ORG, APP_NAME)
    value = settings.value('threshold', DEFAULT_THRESHOLD)
    try:
        value = int(value)
    except (TypeError, ValueError):
        return DEFAULT_THRESHOLD
    return max(MIN_THRESHOLD, min(MAX_THRESHOLD, value))


def set_threshold(value):
    settings = QSettings(SETTINGS_ORG, APP_NAME)
    settings.setValue('threshold', int(value))


def date_to_str(date):
    return date.toString(QT_DATE_FORMAT)


def month_to_str(date):
    return date.toString(QT_MONTH_FORMAT)


def str_to_date(text):
    return QDate.fromString(text, QT_DATE_FORMAT)


def display_date(text):
    return str_to_date(text).toString(DISPLAY_DATE_FORMAT)


def first_day_of_month(date):
    return QDate(date.year(), date.month(), 1)


def last_day_of_month(date):
    return QDate(date.year(), date.month(), date.daysInMonth())
