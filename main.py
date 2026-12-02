"""Точка входа"""
import os
import sys

from PyQt6.QtWidgets import QApplication

from constants import DB_NAME
from database import Database
from main_window import MainWindow
from utils import app_dir


def main():
    app = QApplication(sys.argv)
    db = Database(os.path.join(app_dir(), DB_NAME))
    window = MainWindow(db)
    window.show()
    exit_code = app.exec()
    db.close()
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
