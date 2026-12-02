"""Форма операции: создание и редактирование."""
from PyQt6.QtCore import QDate
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (QButtonGroup, QComboBox, QDateEdit, QDialog,
                             QDoubleSpinBox, QFormLayout, QHBoxLayout,
                             QInputDialog, QLineEdit, QMessageBox,
                             QPushButton, QRadioButton, QVBoxLayout)

from constants import (CURRENCY, DISPLAY_DATE_FORMAT, EXPENSE, INCOME,
                       MAX_AMOUNT, MIN_AMOUNT)
from utils import (date_to_str, format_money, get_threshold, month_to_str,
                   resource_path, str_to_date)


class TransactionForm(QDialog):
    def __init__(self, db, transaction_id=None, parent=None):
        super().__init__(parent)
        self.db = db
        self.transaction_id = transaction_id
        title = 'Изменить операцию' if transaction_id else 'Новая операция'
        self.setWindowTitle(title)
        self.setWindowIcon(QIcon(resource_path('logo.png')))
        self._build_ui()
        self._load_accounts()
        self._load_categories()
        if transaction_id is not None:
            self._load_transaction()

    def _build_ui(self):
        #виджеты
        self.income_radio = QRadioButton('Доход')
        self.expense_radio = QRadioButton('Расход')
        self.expense_radio.setChecked(True)
        kind_group = QButtonGroup(self)
        kind_group.addButton(self.income_radio)
        kind_group.addButton(self.expense_radio)
        self.income_radio.toggled.connect(self._on_kind_changed)

        kind_layout = QHBoxLayout()
        kind_layout.addWidget(self.expense_radio)
        kind_layout.addWidget(self.income_radio)
        kind_layout.addStretch()

        self.date_edit = QDateEdit(QDate.currentDate())
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat(DISPLAY_DATE_FORMAT)

        self.amount_spin = QDoubleSpinBox()
        self.amount_spin.setRange(0.0, MAX_AMOUNT)
        self.amount_spin.setDecimals(2)
        self.amount_spin.setSuffix(f' {CURRENCY}')

        self.category_combo = QComboBox()
        add_category_button = QPushButton('+')
        add_category_button.setFixedWidth(32)
        add_category_button.setToolTip('Новая категория')
        add_category_button.clicked.connect(self._add_category)

        self.account_combo = QComboBox()
        add_account_button = QPushButton('+')
        add_account_button.setFixedWidth(32)
        add_account_button.setToolTip('Новый счёт')
        add_account_button.clicked.connect(self._add_account)

        self.comment_edit = QLineEdit()
        self.comment_edit.setPlaceholderText('Необязательно')

        form = QFormLayout()
        form.addRow('Тип:', kind_layout)
        form.addRow('Дата:', self.date_edit)
        form.addRow('Сумма:', self.amount_spin)
        form.addRow('Категория:',
                    self._combo_row(self.category_combo, add_category_button))
        form.addRow('Счёт:',
                    self._combo_row(self.account_combo, add_account_button))
        form.addRow('Комментарий:', self.comment_edit)

        save_button = QPushButton('Сохранить')
        save_button.setDefault(True)
        save_button.clicked.connect(self.accept)
        cancel_button = QPushButton('Отмена')
        cancel_button.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(save_button)
        buttons.addWidget(cancel_button)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addLayout(buttons)
        self.setMinimumWidth(380)

    @staticmethod
    def _combo_row(combo, button):
        row = QHBoxLayout()
        row.addWidget(combo, 1)
        row.addWidget(button)
        return row

    def _current_kind(self):
        return INCOME if self.income_radio.isChecked() else EXPENSE

    def _on_kind_changed(self, checked):
        self._load_categories()

    def _load_categories(self, select_id=None):
        self.category_combo.clear()
        for category_id, name, _ in self.db.get_categories(
                self._current_kind()):
            self.category_combo.addItem(name, category_id)
        if select_id is not None:
            index = self.category_combo.findData(select_id)
            self.category_combo.setCurrentIndex(max(index, 0))

    def _load_accounts(self, select_id=None):
        self.account_combo.clear()
        for account_id, name, _ in self.db.get_accounts():
            self.account_combo.addItem(name, account_id)
        if select_id is not None:
            index = self.account_combo.findData(select_id)
            self.account_combo.setCurrentIndex(max(index, 0))

    def _load_transaction(self):
        row = self.db.get_transaction(self.transaction_id)
        if row is None:
            return
        _, date, amount, category_id, account_id, comment, kind = row
        if kind == INCOME:
            self.income_radio.setChecked(True)
        else:
            self.expense_radio.setChecked(True)
        self._load_categories(select_id=category_id)
        self._load_accounts(select_id=account_id)
        self.date_edit.setDate(str_to_date(date))
        self.amount_spin.setValue(amount)
        self.comment_edit.setText(comment)

    def _add_category(self):
        """Запрашивает название и создаёт новую категорию."""
        name, ok = QInputDialog.getText(
            self, 'Новая категория', 'Название категории:')
        name = name.strip()
        if not ok or not name:
            return
        try:
            category_id = self.db.add_category(name, self._current_kind())
        except ValueError as error:
            QMessageBox.warning(self, 'Ошибка', str(error))
            return
        self._load_categories(select_id=category_id)

    def _add_account(self):
        """Запрашивает название и начальный баланс нового счёта"""
        name, ok = QInputDialog.getText(
            self, 'Новый счёт', 'Название счёта:')
        name = name.strip()
        if not ok or not name:
            return
        balance, ok = QInputDialog.getDouble(
            self, 'Новый счёт', 'Начальный баланс:', 0.0,
            -MAX_AMOUNT, MAX_AMOUNT, 2)
        if not ok:
            return
        try:
            account_id = self.db.add_account(name, balance)
        except ValueError as error:
            QMessageBox.warning(self, 'Ошибка', str(error))
            return
        self._load_accounts(select_id=account_id)

    def _confirm_limit(self, category_id, date, amount):

        month = month_to_str(date)
        limit = self.db.get_budget(category_id, month)
        if limit is None:
            return True
        spent = self.db.get_spent(category_id, month, self.transaction_id)
        total = spent + amount
        if total > limit:
            answer = QMessageBox.question(
                self, 'Лимит превышен',
                f'Расходы по категории за месяц составят '
                f'{format_money(total)} при лимите {format_money(limit)}.'
                f'\n\nСохранить операцию?',
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No)
            return answer == QMessageBox.StandardButton.Yes
        if total >= limit * get_threshold() / 100:
            QMessageBox.warning(
                self, 'Лимит близко',
                f'С этой операцией будет использовано '
                f'{total / limit * 100:.0f}% лимита категории.')
        return True

    def accept(self):
        amount = self.amount_spin.value()
        category_id = self.category_combo.currentData()
        account_id = self.account_combo.currentData()
        if amount < MIN_AMOUNT:
            QMessageBox.warning(
                self, 'Неверная сумма', 'Сумма должна быть больше нуля.')
            return
        if category_id is None:
            QMessageBox.warning(
                self, 'Нет категории', 'Выберите или создайте категорию.')
            return
        if account_id is None:
            QMessageBox.warning(
                self, 'Нет счёта', 'Выберите или создайте счёт.')
            return
        date = self.date_edit.date()
        if (self._current_kind() == EXPENSE
                and not self._confirm_limit(category_id, date, amount)):
            return
        values = (date_to_str(date), amount, category_id, account_id,
                  self.comment_edit.text().strip())
        if self.transaction_id is None:
            self.db.add_transaction(*values)
        else:
            self.db.update_transaction(self.transaction_id, *values)
        super().accept()
