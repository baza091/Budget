"""Окно отчётов: итоги по категориям и диаграмма расходов."""
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QBrush, QColor, QIcon
from PyQt6.QtWidgets import (QAbstractItemView, QCalendarWidget, QDateEdit,
                             QDialog, QFileDialog, QFormLayout, QGroupBox,
                             QHBoxLayout, QHeaderView, QLabel, QMessageBox,
                             QPushButton, QRadioButton, QTabWidget,
                             QTableWidget, QTableWidgetItem, QVBoxLayout,
                             QWidget)

from constants import (DANGER_COLOR, DISPLAY_DATE_FORMAT, EXPENSE,
                       EXPENSE_COLOR, INCOME, INCOME_COLOR, KIND_NAMES,
                       REPORTS_WINDOW_SIZE)
from files import export_txt_report
from utils import date_to_str, format_money, resource_path


class ReportsWindow(QDialog):

    COLUMNS = ['Категория', 'Тип', 'Сумма']

    def __init__(self, db, start_date, end_date, parent=None):
        super().__init__(parent)
        self.db = db
        self.totals = []
        self.setWindowTitle('Отчёты')
        self.setWindowIcon(QIcon(resource_path('reports.png')))
        self.resize(*REPORTS_WINDOW_SIZE)
        self._build_ui(start_date, end_date)
        self.refresh()

    def _build_ui(self, start_date, end_date):
        self.from_edit = self._make_date_edit(start_date)
        self.to_edit = self._make_date_edit(end_date)
        self.start_radio = QRadioButton('Календарь меняет начало')
        self.end_radio = QRadioButton('Календарь меняет конец')
        self.start_radio.setChecked(True)

        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.clicked.connect(self._on_calendar_clicked)

        period_form = QFormLayout()
        period_form.addRow('С:', self.from_edit)
        period_form.addRow('По:', self.to_edit)
        period_box = QGroupBox('Период')
        period_layout = QVBoxLayout(period_box)
        period_layout.addLayout(period_form)
        period_layout.addWidget(self.start_radio)
        period_layout.addWidget(self.end_radio)
        period_layout.addWidget(self.calendar)

        self.warning_label = QLabel()
        self.warning_label.setStyleSheet(f'color: {DANGER_COLOR};')
        save_button = QPushButton('Сохранить отчёт в TXT')
        save_button.clicked.connect(self.save_report)

        left = QVBoxLayout()
        left.addWidget(period_box)
        left.addWidget(self.warning_label)
        left.addStretch()
        left.addWidget(save_button)

        tabs = QTabWidget()
        tabs.addTab(self._build_totals_tab(), 'Итоги')
        tabs.addTab(self._build_chart_tab(), 'Диаграмма')

        layout = QHBoxLayout(self)
        layout.addLayout(left)
        layout.addWidget(tabs, 1)

    def _make_date_edit(self, date):
        edit = QDateEdit(date)
        edit.setCalendarPopup(True)
        edit.setDisplayFormat(DISPLAY_DATE_FORMAT)
        edit.dateChanged.connect(self.refresh)
        return edit

    def _build_totals_tab(self):
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        self.summary_label = QLabel()

        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(self.table)
        layout.addWidget(self.summary_label)
        return tab

    def _build_chart_tab(self):
        self.figure = Figure(figsize=(5, 4))
        self.canvas = FigureCanvasQTAgg(self.figure)
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.addWidget(self.canvas)
        return tab

    def _period(self):
        return date_to_str(self.from_edit.date()), date_to_str(
            self.to_edit.date())

    def _period_text(self):
        start = self.from_edit.date().toString(DISPLAY_DATE_FORMAT)
        end = self.to_edit.date().toString(DISPLAY_DATE_FORMAT)
        return f'{start} — {end}'

    def _on_calendar_clicked(self, date):
        if self.start_radio.isChecked():
            self.from_edit.setDate(date)
        else:
            self.to_edit.setDate(date)

    def refresh(self, *_):
        date_from, date_to = self._period()
        if date_from > date_to:
            self.warning_label.setText('Начало периода позже конца.')
            self.totals = []
        else:
            self.warning_label.setText('')
            self.totals = self.db.get_totals_by_category(date_from, date_to)
        self._fill_table()
        self._draw_chart()

    def _fill_table(self):
        self.table.setRowCount(len(self.totals))
        income = expense = 0.0
        for row, (name, kind, total) in enumerate(self.totals):
            color = QColor(INCOME_COLOR if kind == INCOME else EXPENSE_COLOR)
            if kind == INCOME:
                income += total
            else:
                expense += total
            values = [name, KIND_NAMES[kind], format_money(total)]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 2:
                    item.setForeground(QBrush(color))
                    item.setTextAlignment(
                        Qt.AlignmentFlag.AlignRight
                        | Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, column, item)
        self.summary_label.setText(
            f'Доходы: {format_money(income)}    '
            f'Расходы: {format_money(expense)}    '
            f'Разница: {format_money(income - expense)}')

    def _draw_chart(self):
        expenses = [(name, total) for name, kind, total in self.totals
                    if kind == EXPENSE]
        self.figure.clear()
        axes = self.figure.add_subplot(111)
        if expenses:
            axes.pie([total for _, total in expenses],
                     labels=[name for name, _ in expenses],
                     autopct='%1.1f%%', startangle=90)
            axes.set_title('Расходы по категориям')
            axes.axis('equal')
        else:
            axes.text(0.5, 0.5, 'Нет расходов за период',
                      ha='center', va='center')
            axes.axis('off')
        self.canvas.draw()

    def save_report(self):
        if not self.totals:
            QMessageBox.information(
                self, 'Нет данных', 'За выбранный период нет операций.')
            return
        path, _ = QFileDialog.getSaveFileName(
            self, 'Сохранить отчёт', 'report.txt',
            'Текстовые файлы (*.txt)')
        if not path:
            return
        if not path.lower().endswith('.txt'):
            path += '.txt'
        try:
            export_txt_report(path, self._period_text(), self.totals)
        except OSError as error:
            QMessageBox.critical(
                self, 'Ошибка', f'Не удалось сохранить файл:\n{error}')
            return
        QMessageBox.information(self, 'Готово', 'Отчёт сохранён.')
