"""Главное окно: список операций, фильтры, баланс."""
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox,
                             QDateEdit, QFileDialog, QGroupBox, QHBoxLayout,
                             QHeaderView, QLabel, QMainWindow, QMessageBox,
                             QPushButton, QTableWidget, QTableWidgetItem,
                             QVBoxLayout, QWidget)

from budget_window import BudgetWindow
from constants import (APP_TITLE, DISPLAY_DATE_FORMAT, EXPENSE_COLOR, INCOME,
                       INCOME_COLOR, LOGO_SIZE, MAIN_WINDOW_SIZE,
                       MAX_SHOWN_ERRORS)
from files import export_csv, import_csv
from reports_window import ReportsWindow
from transaction_form import TransactionForm
from utils import (date_to_str, display_date, first_day_of_month,
                   format_money, last_day_of_month, resource_path)


class MainWindow(QMainWindow):

    COLUMNS = ['Дата', 'Категория', 'Счёт', 'Сумма', 'Комментарий']
    AMOUNT_COLUMN = 3
    COMMENT_COLUMN = 4

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.current_rows = []
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(QIcon(resource_path('logo.png')))
        self.resize(*MAIN_WINDOW_SIZE)
        self._build_ui()
        self._fill_filter_lists()
        self.refresh()

    # ----- создание интерфейса -----

    def _build_ui(self):
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addLayout(self._build_buttons())
        layout.addWidget(self._build_filters())
        layout.addWidget(self._build_table(), 1)
        layout.addLayout(self._build_bottom())
        self.setCentralWidget(central)

    def _make_button(self, text, icon_name, handler):
        button = QPushButton(QIcon(resource_path(icon_name)), text)
        button.clicked.connect(handler)
        return button

    def _build_buttons(self):
        logo = QLabel()
        pixmap = QPixmap(resource_path('logo.png')).scaled(
            LOGO_SIZE, LOGO_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation)
        logo.setPixmap(pixmap)

        row = QHBoxLayout()
        row.addWidget(logo)
        row.addWidget(self._make_button(
            'Добавить', 'add.png', self.add_transaction))
        row.addWidget(self._make_button(
            'Изменить', 'edit.png', self.edit_transaction))
        row.addWidget(self._make_button(
            'Удалить', 'delete.png', self.delete_transaction))
        row.addStretch()
        row.addWidget(self._make_button(
            'Лимиты', 'limits.png', self.open_budgets))
        row.addWidget(self._make_button(
            'Отчёты', 'reports.png', self.open_reports))
        row.addWidget(self._make_button(
            'Импорт CSV', 'import.png', self.import_from_csv))
        row.addWidget(self._make_button(
            'Экспорт CSV', 'export.png', self.export_to_csv))
        return row

    def _build_filters(self):
        today = QDate.currentDate()
        self.from_edit = self._make_date_edit(first_day_of_month(today))
        self.to_edit = self._make_date_edit(last_day_of_month(today))
        self.category_filter = QComboBox()
        self.account_filter = QComboBox()
        self.category_filter.currentIndexChanged.connect(self.refresh)
        self.account_filter.currentIndexChanged.connect(self.refresh)
        self.only_expenses = QCheckBox('Только расходы')
        self.only_expenses.toggled.connect(self.refresh)
        reset_button = QPushButton('Сбросить')
        reset_button.clicked.connect(self.reset_filters)

        row = QHBoxLayout()
        row.addWidget(QLabel('С:'))
        row.addWidget(self.from_edit)
        row.addWidget(QLabel('По:'))
        row.addWidget(self.to_edit)
        row.addWidget(self.category_filter)
        row.addWidget(self.account_filter)
        row.addWidget(self.only_expenses)
        row.addStretch()
        row.addWidget(reset_button)
        box = QGroupBox('Фильтры')
        box.setLayout(row)
        return box

    def _make_date_edit(self, date):
        edit = QDateEdit(date)
        edit.setCalendarPopup(True)
        edit.setDisplayFormat(DISPLAY_DATE_FORMAT)
        edit.dateChanged.connect(self.refresh)
        return edit

    def _build_table(self):
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(
            self.COMMENT_COLUMN, QHeaderView.ResizeMode.Stretch)
        self.table.doubleClicked.connect(self.edit_transaction)
        return self.table

    def _build_bottom(self):
        self.summary_label = QLabel()
        self.balance_label = QLabel()
        font = self.balance_label.font()
        font.setBold(True)
        font.setPointSize(font.pointSize() + 2)
        self.balance_label.setFont(font)
        row = QHBoxLayout()
        row.addWidget(self.summary_label)
        row.addStretch()
        row.addWidget(self.balance_label)
        return row

    # ----- данные -----

    def _fill_combo(self, combo, rows, all_text):
        combo.blockSignals(True)
        selected = combo.currentData()
        combo.clear()
        combo.addItem(all_text, None)
        for row in rows:
            combo.addItem(row[1], row[0])
        index = combo.findData(selected) if selected is not None else 0
        combo.setCurrentIndex(max(index, 0))
        combo.blockSignals(False)

    def _fill_filter_lists(self):
        self._fill_combo(
            self.category_filter, self.db.get_categories(), 'Все категории')
        self._fill_combo(
            self.account_filter, self.db.get_accounts(), 'Все счета')

    def reset_filters(self):
        today = QDate.currentDate()
        for widget in (self.from_edit, self.to_edit, self.category_filter,
                       self.account_filter, self.only_expenses):
            widget.blockSignals(True)
        self.from_edit.setDate(first_day_of_month(today))
        self.to_edit.setDate(last_day_of_month(today))
        self.category_filter.setCurrentIndex(0)
        self.account_filter.setCurrentIndex(0)
        self.only_expenses.setChecked(False)
        for widget in (self.from_edit, self.to_edit, self.category_filter,
                       self.account_filter, self.only_expenses):
            widget.blockSignals(False)
        self.refresh()

    def refresh(self, *_):
        date_from = date_to_str(self.from_edit.date())
        date_to = date_to_str(self.to_edit.date())
        if date_from > date_to:
            self.current_rows = []
            self.statusBar().showMessage('Начальная дата позже конечной')
        else:
            self.current_rows = self.db.get_transactions(
                date_from, date_to, self.category_filter.currentData(),
                self.account_filter.currentData(),
                self.only_expenses.isChecked())
            self.statusBar().clearMessage()
        self._fill_table()
        self.balance_label.setText(
            f'Баланс: {format_money(self.db.get_balance())}')

    def _fill_table(self):
        income = expense = 0.0
        self.table.setRowCount(len(self.current_rows))
        for row, record in enumerate(self.current_rows):
            row_id, date, category, kind, account, amount, comment = record
            is_income = kind == INCOME
            if is_income:
                income += amount
            else:
                expense += amount
            sign = '+' if is_income else '−'
            color = QColor(INCOME_COLOR if is_income else EXPENSE_COLOR)
            values = [display_date(date), category, account,
                      f'{sign}{format_money(amount)}', comment]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 0:
                    item.setData(Qt.ItemDataRole.UserRole, row_id)
                if column == self.AMOUNT_COLUMN:
                    item.setForeground(QBrush(color))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight
                        | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
        self.summary_label.setText(
            f'За период: доходы {format_money(income)}, '
            f'расходы {format_money(expense)}')

    def _selected_id(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return None
        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    def _ask_select_row(self):
        QMessageBox.information(
            self, 'Выберите операцию',
            'Сначала выберите строку в таблице.')

    def _after_change(self):
        """Обновляет всё после изменения данных."""
        self._fill_filter_lists()
        self.refresh()

    # ----- действия -----

    def add_transaction(self):
        form = TransactionForm(self.db, parent=self)
        if form.exec():
            self._after_change()

    def edit_transaction(self, *_):
        transaction_id = self._selected_id()
        if transaction_id is None:
            self._ask_select_row()
            return
        form = TransactionForm(self.db, transaction_id, self)
        if form.exec():
            self._after_change()

    def delete_transaction(self):
        transaction_id = self._selected_id()
        if transaction_id is None:
            self._ask_select_row()
            return
        answer = QMessageBox.question(
            self, 'Удаление', 'Удалить выбранную операцию?',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if answer == QMessageBox.StandardButton.Yes:
            self.db.delete_transaction(transaction_id)
            self.refresh()

    def open_budgets(self):
        BudgetWindow(self.db, self).exec()

    def open_reports(self):
        window = ReportsWindow(
            self.db, self.from_edit.date(), self.to_edit.date(), self)
        window.exec()

    def import_from_csv(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Импорт из CSV', '', 'CSV-файлы (*.csv);;Все файлы (*)')
        if not path:
            return
        try:
            imported, errors = import_csv(path, self.db)
        except (OSError, ValueError) as error:
            QMessageBox.critical(
                self, 'Ошибка импорта',
                f'Не удалось прочитать файл:\n{error}')
            return
        message = (f'Загружено операций: {imported}\n'
                   f'Пропущено строк: {len(errors)}')
        if errors:
            message += '\n\n' + '\n'.join(errors[:MAX_SHOWN_ERRORS])
            if len(errors) > MAX_SHOWN_ERRORS:
                message += '\n...'
        QMessageBox.information(self, 'Импорт завершён', message)
        self._after_change()

    def export_to_csv(self):
        if not self.current_rows:
            QMessageBox.information(
                self, 'Нет данных', 'В таблице нет операций для экспорта.')
            return
        path, _ = QFileDialog.getSaveFileName(
            self, 'Экспорт в CSV', 'operations.csv', 'CSV-файлы (*.csv)')
        if not path:
            return
        if not path.lower().endswith('.csv'):
            path += '.csv'
        try:
            export_csv(path, self.current_rows)
        except OSError as error:
            QMessageBox.critical(
                self, 'Ошибка', f'Не удалось сохранить файл:\n{error}')
            return
        QMessageBox.information(
            self, 'Готово', f'Операций сохранено: {len(self.current_rows)}')
