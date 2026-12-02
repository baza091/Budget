"""Окно месячных лимитов по категориям расходов."""
from PyQt6.QtCore import QDate, Qt
from PyQt6.QtGui import QBrush, QColor, QIcon
from PyQt6.QtWidgets import (QAbstractItemView, QDateEdit, QDialog,
                             QDoubleSpinBox, QHBoxLayout, QHeaderView,
                             QLabel, QMessageBox, QProgressBar, QPushButton,
                             QSlider, QTableWidget, QTableWidgetItem,
                             QVBoxLayout)

from constants import (BUDGET_WINDOW_SIZE, CURRENCY, DANGER_COLOR,
                       DISPLAY_MONTH_FORMAT, EXPENSE, MAX_AMOUNT,
                       MAX_THRESHOLD, MIN_AMOUNT, MIN_THRESHOLD, OK_COLOR,
                       WARNING_COLOR)
from utils import (format_money, get_threshold, month_to_str, resource_path,
                   set_threshold)

NO_LIMIT_TEXT = '—'


class BudgetWindow(QDialog):
    COLUMNS = ['Категория', 'Лимит', 'Потрачено', 'Остаток', 'Заполнение']

    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle('Лимиты по категориям')
        self.setWindowIcon(QIcon(resource_path('limits.png')))
        self.resize(*BUDGET_WINDOW_SIZE)
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        """Создаёт виджеты окна."""
        self.month_edit = QDateEdit(QDate.currentDate())
        self.month_edit.setDisplayFormat(DISPLAY_MONTH_FORMAT)
        self.month_edit.setCalendarPopup(True)
        self.month_edit.dateChanged.connect(self.refresh)

        top = QHBoxLayout()
        top.addWidget(QLabel('Месяц:'))
        top.addWidget(self.month_edit)
        top.addStretch()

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
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)

        self.limit_spin = QDoubleSpinBox()
        self.limit_spin.setRange(0.0, MAX_AMOUNT)
        self.limit_spin.setDecimals(2)
        self.limit_spin.setSuffix(f' {CURRENCY}')
        save_button = QPushButton('Сохранить лимит')
        save_button.clicked.connect(self.save_limit)
        remove_button = QPushButton('Убрать лимит')
        remove_button.clicked.connect(self.remove_limit)

        edit_row = QHBoxLayout()
        edit_row.addWidget(QLabel('Лимит выбранной категории:'))
        edit_row.addWidget(self.limit_spin)
        edit_row.addWidget(save_button)
        edit_row.addWidget(remove_button)
        edit_row.addStretch()

        self.threshold_slider = QSlider(Qt.Orientation.Horizontal)
        self.threshold_slider.setRange(MIN_THRESHOLD, MAX_THRESHOLD)
        self.threshold_slider.setValue(get_threshold())
        self.threshold_label = QLabel()
        self._update_threshold_label(self.threshold_slider.value())
        self.threshold_slider.valueChanged.connect(self._on_threshold_changed)

        threshold_row = QHBoxLayout()
        threshold_row.addWidget(self.threshold_label)
        threshold_row.addWidget(self.threshold_slider, 1)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table)
        layout.addLayout(edit_row)
        layout.addLayout(threshold_row)

    def _month(self):
        return month_to_str(self.month_edit.date())

    def _selected_category_id(self):
        row = self.table.currentRow()
        if row < 0 or self.table.item(row, 0) is None:
            return None
        return self.table.item(row, 0).data(Qt.ItemDataRole.UserRole)

    @staticmethod
    def _make_bar(spent, limit, threshold):
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        if limit is None:
            bar.setValue(0)
            bar.setFormat('нет лимита')
            return bar
        percent = spent / limit * 100
        if percent > 100:
            color = DANGER_COLOR
        elif percent >= threshold:
            color = WARNING_COLOR
        else:
            color = OK_COLOR
        bar.setValue(min(100, int(percent)))
        bar.setFormat(f'{percent:.0f}%')
        bar.setStyleSheet(
            f'QProgressBar::chunk {{ background-color: {color}; }}')
        return bar

    def refresh(self, *_):
        month = self._month()
        categories = self.db.get_categories(EXPENSE)
        limits = self.db.get_budgets(month)
        spent_by_category = self.db.get_spent_by_category(month)
        threshold = self.threshold_slider.value()
        selected_id = self._selected_category_id()

        self.table.setRowCount(len(categories))
        for row, (category_id, name, _) in enumerate(categories):
            limit = limits.get(category_id)
            spent = spent_by_category.get(category_id, 0.0)
            name_item = QTableWidgetItem(name)
            name_item.setData(Qt.ItemDataRole.UserRole, category_id)
            self.table.setItem(row, 0, name_item)
            if limit is None:
                limit_text = remainder_text = NO_LIMIT_TEXT
            else:
                limit_text = format_money(limit)
                remainder_text = format_money(limit - spent)
            self.table.setItem(row, 1, QTableWidgetItem(limit_text))
            self.table.setItem(row, 2, QTableWidgetItem(format_money(spent)))
            remainder_item = QTableWidgetItem(remainder_text)
            if limit is not None and spent > limit:
                remainder_item.setForeground(QBrush(QColor(DANGER_COLOR)))
            self.table.setItem(row, 3, remainder_item)
            self.table.setCellWidget(
                row, 4, self._make_bar(spent, limit, threshold))
            if category_id == selected_id:
                self.table.selectRow(row)

    def _on_selection_changed(self):
        category_id = self._selected_category_id()
        if category_id is None:
            return
        limit = self.db.get_budget(category_id, self._month())
        self.limit_spin.setValue(limit or 0.0)

    def _ask_select_category(self):
        """Сообщение, что категория не выбрана."""
        QMessageBox.information(
            self, 'Выберите категорию',
            'Сначала выберите категорию в таблице.')

    def save_limit(self):
        category_id = self._selected_category_id()
        if category_id is None:
            self._ask_select_category()
            return
        limit = self.limit_spin.value()
        if limit < MIN_AMOUNT:
            QMessageBox.warning(
                self, 'Неверный лимит',
                'Лимит должен быть больше нуля. Чтобы убрать лимит, '
                'нажмите «Убрать лимит».')
            return
        self.db.set_budget(category_id, self._month(), limit)
        self.refresh()

    def remove_limit(self):
        category_id = self._selected_category_id()
        if category_id is None:
            self._ask_select_category()
            return
        self.db.delete_budget(category_id, self._month())
        self.limit_spin.setValue(0.0)
        self.refresh()

    def _update_threshold_label(self, value):
        self.threshold_label.setText(f'Предупреждать с {value}% лимита:')

    def _on_threshold_changed(self, value):
        set_threshold(value)
        self._update_threshold_label(value)
        self.refresh()
