"""Работа с файлами: импорт и экспорт CSV, отчёт в TXT."""
import csv
from datetime import datetime

from constants import (CSV_DELIMITER, CSV_ENCODING, CSV_HEADER, CSV_REQUIRED,
                       DEFAULT_ACCOUNTS, EXPENSE, INCOME, KIND_NAMES,
                       MAX_AMOUNT, MIN_AMOUNT, PY_DATE_FORMAT)


def export_csv(path, rows):
    with open(path, 'w', newline='', encoding=CSV_ENCODING) as file:
        writer = csv.writer(file, delimiter=CSV_DELIMITER)
        writer.writerow(CSV_HEADER)
        for _, date, category, kind, account, amount, comment in rows:
            writer.writerow(
                [date, kind, f'{amount:.2f}', category, account, comment])


def _clean(row, key):
    return (row.get(key) or '').strip()


def parse_row(row):
    try:
        date = datetime.strptime(_clean(row, 'date'), PY_DATE_FORMAT)
    except ValueError:
        raise ValueError('неверная дата, нужен формат ГГГГ-ММ-ДД') from None

    kind = _clean(row, 'type').lower()
    if kind not in (INCOME, EXPENSE):
        raise ValueError('тип должен быть income или expense')

    amount_text = _clean(row, 'amount').replace(' ', '').replace(',', '.')
    try:
        amount = float(amount_text)
    except ValueError:
        raise ValueError('сумма не является числом') from None
    if not MIN_AMOUNT <= amount <= MAX_AMOUNT:
        raise ValueError('сумма должна быть больше нуля')

    category = _clean(row, 'category')
    if not category:
        raise ValueError('не указана категория')

    return {
        'date': date.strftime(PY_DATE_FORMAT),
        'type': kind,
        'amount': amount,
        'category': category,
        'account': _clean(row, 'account') or DEFAULT_ACCOUNTS[0][0],
        'comment': _clean(row, 'comment'),
    }


def import_csv(path, db):
    imported = 0
    errors = []
    with open(path, newline='', encoding=CSV_ENCODING) as file:
        reader = csv.DictReader(file, delimiter=CSV_DELIMITER)
        columns = reader.fieldnames or []
        missing = [name for name in CSV_REQUIRED if name not in columns]
        if missing:
            raise ValueError(
                'В файле нет столбцов: ' + ', '.join(missing)
                + '\nПроверьте заголовок и разделитель «;».')
        try:
            for number, row in enumerate(reader, start=2):
                try:
                    record = parse_row(row)
                    category_id = db.get_or_create_category(
                        record['category'], record['type'])
                    account_id = db.get_or_create_account(record['account'])
                    db.add_transaction(
                        record['date'], record['amount'], category_id,
                        account_id, record['comment'])
                    imported += 1
                except ValueError as error:
                    errors.append(f'Строка {number}: {error}')
        except csv.Error as error:
            raise ValueError(f'Ошибка чтения csv: {error}') from None
    return imported, errors


def export_txt_report(path, period_text, totals):
    income = sum(total for _, kind, total in totals if kind == INCOME)
    expense = sum(total for _, kind, total in totals if kind == EXPENSE)
    lines = [f'Отчёт за период: {period_text}', '']
    for kind in (INCOME, EXPENSE):
        lines.append(f'{KIND_NAMES[kind]}ы по категориям:')
        part = [(name, total) for name, k, total in totals if k == kind]
        if not part:
            lines.append('  нет операций')
        for name, total in part:
            lines.append(f'  {name}: {total:.2f}')
        lines.append('')
    lines.append(f'Всего доходов: {income:.2f}')
    lines.append(f'Всего расходов: {expense:.2f}')
    lines.append(f'Разница: {income - expense:.2f}')
    with open(path, 'w', encoding='utf-8') as file:
        file.write('\n'.join(lines) + '\n')
