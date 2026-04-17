import sys
import psycopg2
import re
import json
from PyQt6.QtCore import Qt, QDate
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QDialog, QLineEdit, QVBoxLayout, QMessageBox,
    QWidget, QTableWidget, QTableWidgetItem, QLabel, QPushButton, QHBoxLayout,
    QDateEdit, QComboBox, QTabWidget, QFormLayout, QHeaderView,
    QGroupBox, QRadioButton, QAbstractItemView, QCalendarWidget, QSizePolicy
)
from PyQt6.QtGui import QColor
from datetime import datetime, timedelta, time
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas

class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Вход в фотостудию")
        self.setGeometry(100, 100, 450, 500)
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, 
                    stop:0 #212121, stop:1 #ab47bc);
                border-radius: 10px;
                font-family: Arial, sans-serif;
                color: #e0e0e0;
            }
            QGroupBox {
                font-size: 14px;
                font-weight: bold;
                color: #26c6da;
                margin-top: 10px;
                border: 1px solid #424242;
                border-radius: 5px;
            }
            QRadioButton {
                font-size: 13px;
                color: #e0e0e0;
                padding: 5px;
            }
            QRadioButton::indicator:checked {
                background-color: #ab47bc;
                border: 2px solid #26c6da;
            }
            QLineEdit {
                padding: 10px;
                border: 1px solid #424242;
                border-radius: 5px;
                background-color: #424242;
                font-size: 13px;
                color: #e0e0e0;
            }
            QLineEdit:focus {
                border: 2px solid #26c6da;
            }
            QLineEdit[error="true"] {
                border: 2px solid #d32f2f;
                background-color: #4f2f2f;
            }
            QLineEdit::placeholder {
                color: #9e9e9e;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QPushButton#cancel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ef5350, stop:1 #d32f2f);
            }
            QPushButton#cancel:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #d32f2f, stop:1 #ef5350);
            }
            QLabel#title {
                font-size: 24px;
                font-weight: bold;
                color: #26c6da;
                padding: 10px;
            }
            QLabel#logo {
                font-size: 40px;
                color: #26c6da;
                text-align: center;
                padding: 20px;
            }
            QToolTip {
                background-color: #424242;
                color: #e0e0e0;
                border: 1px solid #26c6da;
                border-radius: 4px;
            }
        """)
        self.logo_label = QLabel("📸", self)
        self.logo_label.setObjectName("logo")
        self.logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.title_label = QLabel("Фотостудия", self)
        self.title_label.setObjectName("title")
        self.title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.role_group = QGroupBox("Выберите роль")
        self.admin_radio = QRadioButton("Администратор")
        self.photographer_radio = QRadioButton("Фотограф")
        self.client_radio = QRadioButton("Клиент")
        self.role_group_layout = QVBoxLayout()
        self.role_group_layout.addWidget(self.admin_radio)
        self.role_group_layout.addWidget(self.photographer_radio)
        self.role_group_layout.addWidget(self.client_radio)
        self.role_group.setLayout(self.role_group_layout)
        self.email_label = QLabel("Email (для клиента):")
        self.email_label.setVisible(False)
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("Введите email (для клиента)")
        self.email_input.setToolTip("Введите ваш email, зарегистрированный в системе")
        self.email_input.setVisible(False)
        self.password_label = QLabel("Пароль:")
        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Введите пароль")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_input.setToolTip("Введите пароль для выбранной роли")
        self.login_button = QPushButton("Войти")
        self.login_button.clicked.connect(self.check_credentials)
        self.cancel_button = QPushButton("Отмена")
        self.cancel_button.setObjectName("cancel")
        self.cancel_button.clicked.connect(self.reject)
        layout = QVBoxLayout()
        layout.addWidget(self.logo_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.role_group)
        layout.addWidget(self.email_label)
        layout.addWidget(self.email_input)
        layout.addWidget(self.password_label)
        layout.addWidget(self.password_input)
        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(self.login_button)
        buttons_layout.addWidget(self.cancel_button)
        layout.addLayout(buttons_layout)
        layout.addStretch()
        self.setLayout(layout)
        self.admin_radio.setChecked(True)
        self.user_role = None
        self.client_id = None
        self.client_radio.toggled.connect(self.toggle_email_input)

    def toggle_email_input(self, checked):
        self.email_label.setVisible(checked)
        self.email_input.setVisible(checked)

    def check_credentials(self):
        password = self.password_input.text().strip()
        email = self.email_input.text().strip()
        self.email_input.setProperty("error", False)
        self.password_input.setProperty("error", False)
        self.email_input.style().unpolish(self.email_input)
        self.email_input.style().polish(self.email_input)
        self.password_input.style().unpolish(self.password_input)
        self.password_input.style().polish(self.password_input)
        if self.admin_radio.isChecked():
            if password == "admin":
                self.user_role = "admin"
                self.accept()
            else:
                self.password_input.setProperty("error", True)
                self.password_input.style().unpolish(self.password_input)
                self.password_input.style().polish(self.password_input)
                QMessageBox.warning(self, "Ошибка", "Неверный пароль для администратора")
        elif self.photographer_radio.isChecked():
            if password == "photo":
                self.user_role = "photographer"
                self.accept()
            else:
                self.password_input.setProperty("error", True)
                self.password_input.style().unpolish(self.password_input)
                self.password_input.style().polish(self.password_input)
                QMessageBox.warning(self, "Ошибка", "Неверный пароль для фотографа")
        elif self.client_radio.isChecked():
            if not email:
                self.email_input.setProperty("error", True)
                self.email_input.style().unpolish(self.email_input)
                self.email_input.style().polish(self.email_input)
                QMessageBox.warning(self, "Ошибка", "Введите email")
                return
            if password == "client":
                try:
                    conn = psycopg2.connect(
                        dbname="photo_studio",
                        user="postgres",
                        password="mklsnnst",
                        host="localhost",
                        port="5432"
                    )
                    cur = conn.cursor()
                    cur.execute("SELECT client_id FROM Clients WHERE email = %s", (email,))
                    result = cur.fetchone()
                    if result:
                        self.client_id = result[0]
                        self.user_role = "client"
                        self.accept()
                    else:
                        self.email_input.setProperty("error", True)
                        self.email_input.style().unpolish(self.email_input)
                        self.email_input.style().polish(self.email_input)
                        QMessageBox.warning(self, "Ошибка", "Клиент с таким email не найден")
                    cur.close()
                    conn.close()
                except psycopg2.Error as e:
                    QMessageBox.critical(self, "Ошибка", f"Ошибка базы данных: {e.pgerror}")
            else:
                self.password_input.setProperty("error", True)
                self.password_input.style().unpolish(self.password_input)
                self.password_input.style().polish(self.password_input)
                QMessageBox.warning(self, "Ошибка", "Неверный пароль для клиента")
        else:
            QMessageBox.warning(self, "Ошибка", "Выберите роль")

class AddClientDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить клиента")
        self.setGeometry(100, 100, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QLineEdit:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
        """)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("ФИО клиента")
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("+79991234567")
        self.email_input = QLineEdit()
        self.email_input.setPlaceholderText("example@example.com")
        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_client)
        layout = QFormLayout()
        layout.addRow("ФИО:", self.name_input)
        layout.addRow("Телефон:", self.phone_input)
        layout.addRow("Email:", self.email_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)

    def save_client(self):
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        if not name or not phone or not email:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля")
            return
        if not re.match(r'^[A-Za-z0-9._%-]+@[A-Za-z0-9.-]+[.][A-Za-z]+$', email):
            QMessageBox.warning(self, "Ошибка", "Некорректный email!")
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO Clients (full_name, phone, email)
                VALUES (%s, %s, %s)
            """, (name, phone, email))
            conn.commit()
            QMessageBox.information(self, "Успех", "Клиент успешно добавлен")
            self.accept()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при добавлении клиента: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class EditClientDialog(QDialog):
    def __init__(self, client_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать клиента")
        self.setGeometry(100, 100, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QLineEdit:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
        """)
        self.client_id = client_data[0]
        self.name_input = QLineEdit(client_data[1])
        self.phone_input = QLineEdit(client_data[2])
        self.email_input = QLineEdit(client_data[3])
        self.save_button = QPushButton("Сохранить изменения")
        self.save_button.clicked.connect(self.save_edited_client)
        layout = QFormLayout()
        layout.addRow("ФИО:", self.name_input)
        layout.addRow("Телефон:", self.phone_input)
        layout.addRow("Email:", self.email_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)

    def save_edited_client(self):
        name = self.name_input.text().strip()
        phone = self.phone_input.text().strip()
        email = self.email_input.text().strip()
        if not name or not phone or not email:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля!")
            return
        if not re.match(r'^[A-Za-z0-9._%-]+@[A-Za-z0-9.-]+[.][A-Za-z]+$', email):
            QMessageBox.warning(self, "Ошибка", "Некорректный email!")
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                UPDATE Clients SET full_name = %s, phone = %s, email = %s
                WHERE client_id = %s
            """, (name, phone, email, self.client_id))
            conn.commit()
            QMessageBox.information(self, "Успех", "Клиент успешно изменён!")
            self.accept()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить клиента: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class AddServiceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить услугу")
        self.setGeometry(100, 100, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QLineEdit:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
        """)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Название услуги")
        self.desc_input = QLineEdit()
        self.desc_input.setPlaceholderText("Описание услуги")
        self.price_input = QLineEdit()
        self.price_input.setPlaceholderText("Цена (например, 5000.00)")
        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_service)
        layout = QFormLayout()
        layout.addRow("Название:", self.name_input)
        layout.addRow("Описание:", self.desc_input)
        layout.addRow("Цена:", self.price_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)

    def save_service(self):
        name = self.name_input.text().strip()
        desc = self.desc_input.text().strip()
        price = self.price_input.text().strip()
        if not name or not desc or not price:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля")
            return
        try:
            price_val = float(price)
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Некорректная цена")
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO Services (service_name, description, price)
                VALUES (%s, %s, %s)
            """, (name, desc, price_val))
            conn.commit()
            QMessageBox.information(self, "Успех", "Услуга успешно добавлена")
            self.accept()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при добавлении услуги: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class EditServiceDialog(QDialog):
    def __init__(self, service_data, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать услугу")
        self.setGeometry(100, 100, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QLineEdit {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QLineEdit:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
        """)
        self.service_id = service_data[0]
        self.name_input = QLineEdit(service_data[1])
        self.desc_input = QLineEdit(service_data[2])
        self.price_input = QLineEdit(str(service_data[3]))
        self.save_button = QPushButton("Сохранить изменения")
        self.save_button.clicked.connect(self.save_edited_service)
        layout = QFormLayout()
        layout.addRow("Название:", self.name_input)
        layout.addRow("Описание:", self.desc_input)
        layout.addRow("Цена:", self.price_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)

    def save_edited_service(self):
        name = self.name_input.text().strip()
        desc = self.desc_input.text().strip()
        price = self.price_input.text().strip()
        if not name or not desc or not price:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля!")
            return
        try:
            price_val = float(price)
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Некорректная цена")
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                UPDATE Services SET service_name = %s, description = %s, price = %s
                WHERE service_id = %s
            """, (name, desc, price_val, self.service_id))
            conn.commit()
            QMessageBox.information(self, "Успех", "Услуга успешно изменена!")
            self.accept()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось обновить услугу: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class AddScheduleSlotDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавить слот")
        self.setGeometry(100, 100, 400, 200)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QDateEdit, QComboBox {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QDateEdit:focus, QComboBox:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
            QDateEdit::drop-down, QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QDateEdit::down-arrow, QComboBox::down-arrow {
                image: none;
                background: #26c6da;
                width: 10px;
                height: 10px;
                border-radius: 2px;
            }
        """)
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(datetime.now().date())
        self.time_input = QComboBox()
        self.time_input.addItems(["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00"])
        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_slot)
        layout = QFormLayout()
        layout.addRow("Дата:", self.date_input)
        layout.addRow("Время:", self.time_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)

    def save_slot(self):
        date = self.date_input.date().toString("yyyy-MM-dd")
        time = self.time_input.currentText() + ":00"
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                SELECT 1 FROM Schedule WHERE date = %s AND time = %s
            """, (date, time))
            if cur.fetchone():
                QMessageBox.warning(self, "Ошибка", "Слот уже существует!")
                return
            cur.execute("""
                INSERT INTO Schedule (date, time, is_available)
                VALUES (%s, %s, TRUE)
            """, (date, time))
            conn.commit()
            QMessageBox.information(self, "Успех", "Слот успешно добавлен")
            self.accept()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при добавлении слота: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class AddAppointmentDialog(QDialog):
    def __init__(self, parent=None, client_id=None):
        super().__init__(parent)
        print("Debug: Initializing AddAppointmentDialog")
        self.setWindowTitle("Добавить запись")
        self.setGeometry(100, 100, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QComboBox, QDateEdit {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QComboBox:focus, QDateEdit:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
            QComboBox::drop-down, QDateEdit::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow, QDateEdit::down-arrow {
                image: none;
                background: #26c6da;
                width: 10px;
                height: 10px;
                border-radius: 2px;
            }
        """)
        self.client_id = client_id
        self.client_combo = QComboBox()
        self.service_combo = QComboBox()
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(datetime.now().date())
        self.time_input = QComboBox()
        self.save_button = QPushButton("Сохранить")
        self.save_button.clicked.connect(self.save_appointment)
        layout = QFormLayout()
        layout.addRow("Клиент:", self.client_combo)
        layout.addRow("Услуга:", self.service_combo)
        layout.addRow("Дата:", self.date_input)
        layout.addRow("Время:", self.time_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)
        self.date_input.blockSignals(True)
        self.load_clients()
        self.load_services()
        self.date_input.blockSignals(False)
        self.date_input.dateChanged.connect(self.update_time_slots)
        self.update_time_slots()
        if self.client_id:
            self.client_combo.setEnabled(False)
            for i in range(self.client_combo.count()):
                if self.client_combo.itemData(i) == self.client_id:
                    self.client_combo.setCurrentIndex(i)
                    break
        print("Debug: AddAppointmentDialog initialized")

    def load_clients(self):
        print("Debug: Loading clients")
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("SELECT client_id, full_name FROM Clients ORDER BY full_name")
            clients = cur.fetchall()
            self.client_combo.clear()
            for client_id, full_name in clients:
                self.client_combo.addItem(full_name, client_id)
            cur.close()
            conn.close()
            print(f"Debug: Loaded {self.client_combo.count()} clients")
        except psycopg2.Error as e:
            print(f"Debug: Database error in load_clients: {e.pgerror}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить клиентов: {e.pgerror}")
        except Exception as e:
            print(f"Debug: Unexpected error in load_clients: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Необработанная ошибка: {str(e)}")

    def load_services(self):
        print("Debug: Loading services")
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("SELECT service_id, service_name FROM Services ORDER BY service_name")
            services = cur.fetchall()
            self.service_combo.clear()
            for service_id, service_name in services:
                self.service_combo.addItem(service_name, service_id)
            cur.close()
            conn.close()
            print(f"Debug: Loaded {self.service_combo.count()} services")
        except psycopg2.Error as e:
            print(f"Debug: Database error in load_services: {e.pgerror}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить услуги: {e.pgerror}")
        except Exception as e:
            print(f"Debug: Unexpected error in load_services: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Необработанная ошибка: {str(e)}")

    def update_time_slots(self):
        print("Debug: Updating time slots")
        selected_date = self.date_input.date().toString("yyyy-MM-dd")
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                SELECT time FROM Schedule
                WHERE date = %s AND is_available = TRUE
                ORDER BY time
            """, (selected_date,))
            times = [row[0].strftime("%H:%M") for row in cur.fetchall()]
            self.time_input.blockSignals(True)
            self.time_input.clear()
            if times:
                self.time_input.addItems(times)
                self.save_button.setEnabled(True)
                print(f"Debug: Loaded {len(times)} time slots: {times}")
            else:
                self.time_input.addItem("Нет свободных слотов")
                self.save_button.setEnabled(False)
                print("Debug: No available time slots")
            self.time_input.blockSignals(False)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            print(f"Debug: Database error in update_time_slots: {e.pgerror}")
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить слоты: {e.pgerror}")
        except Exception as e:
            print(f"Debug: Unexpected error in update_time_slots: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Необработанная ошибка: {str(e)}")

    def save_appointment(self):
        print("Debug: Entering save_appointment")
        client_id = self.client_id if self.client_id else self.client_combo.currentData()
        service_id = self.service_combo.currentData()
        date = self.date_input.date().toString("yyyy-MM-dd")
        time_text = self.time_input.currentText()
        if not client_id or not service_id:
            print("Debug: Invalid client_id or service_id")
            QMessageBox.warning(self, "Ошибка", "Выберите клиента и услугу")
            return
        if time_text == "Нет свободных слотов":
            print("Debug: No available slots")
            QMessageBox.warning(self, "Ошибка", "Нет доступных слотов для выбранной даты!")
            return
        if not re.match(r'^\d{2}:\d{2}$', time_text):
            print("Debug: Invalid time format", time_text)
            QMessageBox.critical(self, "Ошибка", f"Некорректный формат времени: {time_text}")
            return
        time = f"{time_text}:00"
        status = "Запланировано"
        print(f"Debug: Attempting to save appointment: client_id={client_id}, service_id={service_id}, date={date}, time={time}, status={status}")
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO Appointments (client_id, service_id, date, time, status)
                VALUES (%s, %s, %s, %s, %s)
            """, (client_id, service_id, date, time, status))
            cur.execute("""
                UPDATE Schedule SET is_available = FALSE
                WHERE date = %s AND time = %s
            """, (date, time))
            conn.commit()
            print("Debug: Appointment saved successfully")
            QMessageBox.information(self, "Успех", "Запись успешно добавлена")
            self.accept()
            if hasattr(self.parent(), 'calendar'):
                selected_date = self.parent().calendar.selectedDate().toString("yyyy-MM-dd")
                if selected_date == date:
                    print(f"Debug: Updating schedule for date={selected_date}")
                    self.parent().filter_schedule(selected_date=selected_date)
        except psycopg2.Error as e:
            print(f"Debug: Database error: {e.pgerror}")
            if 'Этот слот уже занят' in str(e.pgerror):
                QMessageBox.critical(self, "Ошибка", "Выбранный слот уже занят!")
            else:
                QMessageBox.critical(self, "Ошибка", f"Ошибка при добавлении записи: {e.pgerror}")
        except Exception as e:
            print(f"Debug: Unexpected error in save_appointment: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Необработанная ошибка: {str(e)}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class EditAppointmentDialog(QDialog):
    def __init__(self, appointment_data, parent=None, client_id=None):
        super().__init__(parent)
        self.setWindowTitle("Редактировать запись")
        self.setGeometry(100, 100, 400, 300)
        self.setStyleSheet("""
            QDialog {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QComboBox, QDateEdit {
                padding: 8px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QComboBox:focus, QDateEdit:focus {
                border: 2px solid #26c6da;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLabel {
                color: #e0e0e0;
            }
            QComboBox::drop-down, QDateEdit::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow, QDateEdit::down-arrow {
                image: none;
                background: #26c6da;
                width: 10px;
                height: 10px;
                border-radius: 2px;
            }
        """)
        self.appointment_id = appointment_data[0]
        self.client_id = client_id
        self.client_combo = QComboBox()
        self.service_combo = QComboBox()
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.time_input = QComboBox()
        self.time_input.addItems(["09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00"])
        self.status_combo = QComboBox()
        self.status_combo.addItems(["Запланировано", "Завершено", "Отменено"])
        self.save_button = QPushButton("Сохранить изменения")
        self.save_button.clicked.connect(self.save_edited_appointment)
        layout = QFormLayout()
        layout.addRow("Клиент:", self.client_combo)
        layout.addRow("Услуга:", self.service_combo)
        layout.addRow("Дата:", self.date_input)
        layout.addRow("Время:", self.time_input)
        layout.addRow("Статус:", self.status_combo)
        layout.addRow(self.save_button)
        self.setLayout(layout)
        self.load_clients(appointment_data[1])
        self.load_services(appointment_data[2])
        date_value = appointment_data[3]
        if isinstance(date_value, str):
            date_obj = datetime.strptime(date_value, "%Y-%m-%d").date()
        else:
            date_obj = date_value
        self.date_input.setDate(date_obj)
        time_value = appointment_data[4]
        try:
            if len(time_value.split(':')) == 3:
                time_str = time_value.split(":")[0] + ":" + time_value.split(":")[1]
            else:
                time_str = time_value
            self.time_input.setCurrentText(time_str)
        except ValueError as e:
            QMessageBox.critical(self, "Ошибка", f"Некорректный формат времени в данных: {time_value}")
            self.reject()

        self.status_combo.setCurrentText(appointment_data[5])
        if self.client_id:
            self.client_combo.setEnabled(False)
            for i in range(self.client_combo.count()):
                if self.client_combo.itemData(i) == self.client_id:
                    self.client_combo.setCurrentIndex(i)
                    break

    def load_clients(self, selected_id):
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("SELECT client_id, full_name FROM Clients ORDER BY full_name")
            clients = cur.fetchall()
            self.client_combo.clear()
            for client_id, full_name in clients:
                self.client_combo.addItem(full_name, client_id)
                if client_id == selected_id:
                    self.client_combo.setCurrentIndex(self.client_combo.count() - 1)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить клиентов: {e.pgerror}")

    def load_services(self, selected_id):
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("SELECT service_id, service_name FROM Services ORDER BY service_name")
            services = cur.fetchall()
            self.service_combo.clear()
            for service_id, service_name in services:
                self.service_combo.addItem(service_name, service_id)
                if service_id == selected_id:
                    self.service_combo.setCurrentIndex(self.service_combo.count() - 1)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось загрузить услуги: {e.pgerror}")

    def save_edited_appointment(self):
        client_id = self.client_id if self.client_id else self.client_combo.currentData()
        service_id = self.service_combo.currentData()
        date = self.date_input.date().toString("yyyy-MM-dd")
        time = self.time_input.currentText() + ":00"
        status = self.status_combo.currentText()
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                UPDATE Appointments 
                SET client_id = %s, service_id = %s, date = %s, time = %s, status = %s
                WHERE appointment_id = %s
            """, (client_id, service_id, date, time, status, self.appointment_id))
            conn.commit()
            QMessageBox.information(self, "Успех", "Запись успешно изменена!")
            self.accept()
        except psycopg2.Error as e:
            if 'Этот слот уже занят' in str(e.pgerror):
                QMessageBox.critical(self, "Ошибка", "Выбранный слот уже занят!")
            else:
                QMessageBox.critical(self, "Ошибка", f"Не удалось обновить запись: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

class MainWindow(QMainWindow):
    def __init__(self, user_role, client_id=None):
        super().__init__()
        self.user_role = user_role
        self.client_id = client_id
        self.show_only_my_appointments = False
        self.setWindowTitle(f"Фотостудия ({self.user_role.capitalize()})")
        self.setGeometry(100, 100, 1200, 800)
        self.setStyleSheet("""
            QMainWindow {
                background-color: #212121;
                color: #e0e0e0;
                font-family: Arial, sans-serif;
            }
            QTableWidget {
                background-color: #2d2d2d;
                border: 1px solid #424242;
                font-size: 12px;
                border-radius: 4px;
                color: #e0e0e0;
                gridline-color: #424242;
            }
            QTableWidget::item {
                padding: 5px;
            }
            QTableWidget::item:selected {
                background-color: #26c6da;
                color: #ffffff;
            }
            QHeaderView::section {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                padding: 5px;
                border: none;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
                color: #e0e0e0;
                border: none;
                padding: 5px 10px;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QPushButton:checked {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #7b1fa2, stop:1 #ab47bc);
            }
            QLineEdit, QDateEdit, QComboBox {
                padding: 5px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QLineEdit:focus, QDateEdit:focus, QComboBox:focus {
                border: 2px solid #26c6da;
            }
            QTabWidget::pane {
                border: 1px solid #424242;
                background: #2d2d2d;
                border-radius: 4px;
            }
            QTabBar::tab {
                background: #424242;
                color: #e0e0e0;
                padding: 8px;
                border: 1px solid #424242;
                border-bottom: none;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background: #26c6da;
                color: #ffffff;
                margin-bottom: -1px;
            }
            QCalendarWidget {
                background-color: #2d2d2d;
                color: #e0e0e0;
            }
            QCalendarWidget QToolButton {
                background-color: #424242;
                color: #e0e0e0;
            }
            QCalendarWidget QMenu {
                background-color: #424242;
                color: #e0e0e0;
            }
            QCalendarWidget QSpinBox {
                background-color: #424242;
                color: #e0e0e0;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
            }
            QCalendarWidget QAbstractItemView {
                background-color: #2d2d2d;
                color: #e0e0e0;
                selection-background-color: #26c6da;
                selection-color: #ffffff;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                background: #26c6da;
                width: 10px;
                height: 10px;
                border-radius: 2px;
            }
            QDateEdit::drop-down {
                border: none;
                width: 20px;
            }
            QDateEdit::down-arrow {
                image: none;
                background: #26c6da;
                width: 10px;
                height: 10px;
                border-radius: 2px;
            }
            QToolTip {
                background-color: #424242;
                color: #e0e0e0;
                border: 1px solid #26c6da;
                border-radius: 4px;
            }
        """)
        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)
        self.init_clients_tab()
        self.init_services_tab()
        self.init_appointments_tab()
        self.init_schedule_tab()
        self.init_statistics_tab()
        self.init_archive_tab()
        if self.user_role == "photographer":
            self.tab_widget.setTabEnabled(0, False)
            self.tab_widget.setTabEnabled(1, False)
            self.tab_widget.setTabEnabled(2, False)
            self.tab_widget.setTabEnabled(4, False)
            self.tab_widget.setTabEnabled(5, False)
        elif self.user_role == "client":
            self.tab_widget.setTabEnabled(0, False)
            self.tab_widget.setTabEnabled(2, False)
            self.tab_widget.setTabEnabled(4, False)
            self.tab_widget.setTabEnabled(5, False)

    def init_clients_tab(self):
        clients_tab = QWidget()
        layout = QVBoxLayout()
        self.clients_table = QTableWidget()
        self.clients_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.clients_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        buttons_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по ФИО, телефону или email")
        self.search_button = QPushButton("Найти")
        self.search_button.clicked.connect(self.search_clients)
        self.load_clients_button = QPushButton("Обновить список")
        self.load_clients_button.clicked.connect(self.load_clients)
        self.add_client_button = QPushButton("Добавить клиента")
        self.add_client_button.clicked.connect(self.show_add_client_dialog)
        self.edit_client_button = QPushButton("Редактировать клиента")
        self.edit_client_button.clicked.connect(self.edit_selected_client)
        self.delete_client_button = QPushButton("Удалить клиента")
        self.delete_client_button.clicked.connect(self.delete_selected_client)
        buttons_layout.addWidget(QLabel("Поиск:"))
        buttons_layout.addWidget(self.search_input)
        buttons_layout.addWidget(self.search_button)
        buttons_layout.addWidget(self.add_client_button)
        buttons_layout.addWidget(self.edit_client_button)
        buttons_layout.addWidget(self.delete_client_button)
        buttons_layout.addWidget(self.load_clients_button)
        layout.addLayout(buttons_layout)
        layout.addWidget(self.clients_table)
        clients_tab.setLayout(layout)
        self.tab_widget.addTab(clients_tab, "Клиенты")
        self.load_clients()

    def load_clients(self):
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            cur.execute("SELECT client_id, full_name, phone, email FROM Clients ORDER BY full_name")
            clients = cur.fetchall()
            headers = ["ID", "ФИО", "Телефон", "Email"]
            self.display_data(self.clients_table, clients, headers)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке клиентов: {e.pgerror}")

    def show_add_client_dialog(self):
        dialog = AddClientDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_clients()

    def edit_selected_client(self):
        selected_row = self.clients_table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите клиента для редактирования!")
            return
        client_id = int(self.clients_table.item(selected_row, 0).text())
        full_name = self.clients_table.item(selected_row, 1).text()
        phone = self.clients_table.item(selected_row, 2).text()
        email = self.clients_table.item(selected_row, 3).text()
        dialog = EditClientDialog((client_id, full_name, phone, email), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_clients()

    def delete_selected_client(self):
        selected_row = self.clients_table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите клиента для удаления!")
            return
        client_id = int(self.clients_table.item(selected_row, 0).text())
        reply = QMessageBox.question(self, "Подтверждение", "Вы уверены, что хотите удалить этого клиента?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            cur.execute("DELETE FROM Clients WHERE client_id = %s", (client_id,))
            conn.commit()
            QMessageBox.information(self, "Успех", "Клиент удален!")
            self.load_clients()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить клиента: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

    def search_clients(self):
        search_text = self.search_input.text().strip()
        if not search_text:
            self.load_clients()
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            query = """
                SELECT client_id, full_name, phone, email 
                FROM Clients 
                WHERE full_name ILIKE %s OR phone ILIKE %s OR email ILIKE %s
                ORDER BY full_name
            """
            pattern = f"%{search_text}%"
            cur.execute(query, (pattern, pattern, pattern))
            clients = cur.fetchall()
            headers = ["ID", "ФИО", "Телефон", "Email"]
            self.display_data(self.clients_table, clients, headers)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при поиске клиентов: {e.pgerror}")

    def init_services_tab(self):
        services_tab = QWidget()
        layout = QVBoxLayout()
        self.services_table = QTableWidget()
        self.services_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.services_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        buttons_layout = QHBoxLayout()
        self.load_services_button = QPushButton("Обновить список")
        self.load_services_button.clicked.connect(self.load_services)
        if self.user_role == "admin":
            self.add_service_button = QPushButton("Добавить услугу")
            self.add_service_button.clicked.connect(self.show_add_service_dialog)
            self.edit_service_button = QPushButton("Редактировать услугу")
            self.edit_service_button.clicked.connect(self.edit_selected_service)
            self.delete_service_button = QPushButton("Удалить услугу")
            self.delete_service_button.clicked.connect(self.delete_selected_service)
            buttons_layout.addWidget(self.add_service_button)
            buttons_layout.addWidget(self.edit_service_button)
            buttons_layout.addWidget(self.delete_service_button)
        buttons_layout.addWidget(self.load_services_button)
        layout.addLayout(buttons_layout)
        layout.addWidget(self.services_table)
        services_tab.setLayout(layout)
        self.tab_widget.addTab(services_tab, "Услуги")
        self.load_services()

    def load_services(self):
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            cur.execute("SELECT service_id, service_name, description, price FROM Services ORDER BY service_name")
            services = cur.fetchall()
            headers = ["ID", "Название", "Описание", "Цена"]
            self.display_data(self.services_table, services, headers)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке услуг: {e.pgerror}")

    def show_add_service_dialog(self):
        dialog = AddServiceDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_services()

    def edit_selected_service(self):
        selected_row = self.services_table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите услугу для редактирования!")
            return
        service_id = int(self.services_table.item(selected_row, 0).text())
        service_name = self.services_table.item(selected_row, 1).text()
        description = self.services_table.item(selected_row, 2).text()
        price = float(self.services_table.item(selected_row, 3).text())
        dialog = EditServiceDialog((service_id, service_name, description, price), self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.load_services()

    def delete_selected_service(self):
        selected_row = self.services_table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите услугу для удаления!")
            return
        service_id = int(self.services_table.item(selected_row, 0).text())
        reply = QMessageBox.question(self, "Подтверждение", "Вы уверены, что хотите удалить эту услугу?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            cur.execute("DELETE FROM Services WHERE service_id = %s", (service_id,))
            conn.commit()
            QMessageBox.information(self, "Успех", "Услуга удалена!")
            self.load_services()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить услугу: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

    def init_appointments_tab(self):
        print("Debug: Initializing appointments tab")
        appointments_tab = QWidget()
        layout = QVBoxLayout()
        self.appointments_table = QTableWidget()
        self.appointments_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.appointments_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        buttons_layout = QHBoxLayout()
        self.load_appointments_button = QPushButton("Обновить список")
        self.load_appointments_button.clicked.connect(self.load_appointments)
        self.add_appointment_button = QPushButton("Добавить запись")
        self.add_appointment_button.clicked.connect(self.show_add_appointment_dialog)
        self.edit_appointment_button = QPushButton("Редактировать запись")
        self.edit_appointment_button.clicked.connect(self.edit_selected_appointment)
        self.delete_appointment_button = QPushButton("Удалить запись")
        self.delete_appointment_button.clicked.connect(self.delete_selected_appointment)
        self.date_filter_input = QDateEdit()
        self.date_filter_input.setCalendarPopup(True)
        self.date_filter_input.setDate(datetime.now().date())
        self.filter_by_date_button = QPushButton("Фильтр по дате")
        self.filter_by_date_button.clicked.connect(self.filter_appointments_by_date)
        self.reset_filter_button = QPushButton("Сбросить фильтр")
        self.reset_filter_button.clicked.connect(self.load_appointments)
        buttons_layout.addWidget(self.add_appointment_button)
        buttons_layout.addWidget(self.edit_appointment_button)
        buttons_layout.addWidget(self.delete_appointment_button)
        buttons_layout.addWidget(QLabel("Дата:"))
        buttons_layout.addWidget(self.date_filter_input)
        buttons_layout.addWidget(self.filter_by_date_button)
        buttons_layout.addWidget(self.reset_filter_button)
        buttons_layout.addWidget(self.load_appointments_button)
        layout.addLayout(buttons_layout)
        layout.addWidget(self.appointments_table)
        appointments_tab.setLayout(layout)
        self.tab_widget.addTab(appointments_tab, "Записи")
        self.load_appointments()
        print("Debug: Appointments tab initialized")
    def load_appointments(self, selected_date=None):
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            if selected_date:
                query = """
                    SELECT a.appointment_id, c.full_name, s.service_name, a.date, a.time, a.status
                    FROM Appointments a
                    JOIN Clients c ON a.client_id = c.client_id
                    JOIN Services s ON a.service_id = s.service_id
                    WHERE a.date = %s
                    ORDER BY a.date, a.time
                """
                cur.execute(query, (selected_date,))
            else:
                query = """
                    SELECT a.appointment_id, c.full_name, s.service_name, a.date, a.time, a.status
                    FROM Appointments a
                    JOIN Clients c ON a.client_id = c.client_id
                    JOIN Services s ON a.service_id = s.service_id
                    ORDER BY a.date, a.time
                """
                cur.execute(query)
            appointments = cur.fetchall()
            headers = ["ID", "Клиент", "Услуга", "Дата", "Время", "Статус"]
            self.display_data(self.appointments_table, appointments, headers)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке записей: {e.pgerror}")

    def filter_appointments_by_date(self):
        selected_date = self.date_filter_input.date().toString("yyyy-MM-dd")
        self.load_appointments(selected_date)

    def show_add_appointment_dialog(self):
        print("Debug: Entering show_add_appointment_dialog")
        try:
            dialog = AddAppointmentDialog(self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                print("Debug: Appointment dialog accepted")
                self.load_appointments()
            else:
                print("Debug: Appointment dialog rejected")
        except Exception as e:
            print(f"Debug: Error in show_add_appointment_dialog: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка при открытии диалога: {str(e)}")
        print("Debug: Exiting show_add_appointment_dialog")

    def edit_selected_appointment(self):
        selected_row = self.appointments_table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для редактирования!")
            return
        appointment_id = int(self.appointments_table.item(selected_row, 0).text())
        client_name = self.appointments_table.item(selected_row, 1).text()
        service_name = self.appointments_table.item(selected_row, 2).text()
        date = self.appointments_table.item(selected_row, 3).text()
        time = self.appointments_table.item(selected_row, 4).text()
        status = self.appointments_table.item(selected_row, 5).text()
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            cur.execute("SELECT client_id FROM Clients WHERE full_name = %s", (client_name,))
            client_id = cur.fetchone()[0]
            cur.execute("SELECT service_id FROM Services WHERE service_name = %s", (service_name,))
            service_id = cur.fetchone()[0]
            cur.close()
            conn.close()
            dialog = EditAppointmentDialog((appointment_id, client_id, service_id, date, time, status), self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self.load_appointments()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при редактировании записи: {e.pgerror}")

    def delete_selected_appointment(self):
        selected_row = self.appointments_table.currentRow()
        if selected_row == -1:
            QMessageBox.warning(self, "Ошибка", "Выберите запись для удаления!")
            return
        appointment_id = int(self.appointments_table.item(selected_row, 0).text())
        reply = QMessageBox.question(self, "Подтверждение", "Вы уверены, что хотите удалить эту запись?")
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            cur.execute("SELECT date, time FROM Appointments WHERE appointment_id = %s", (appointment_id,))
            date, time = cur.fetchone()
            cur.execute("DELETE FROM Appointments WHERE appointment_id = %s", (appointment_id,))
            cur.execute("UPDATE Schedule SET is_available = TRUE WHERE date = %s AND time = %s", (date, time))
            conn.commit()
            QMessageBox.information(self, "Успех", "Запись удалена!")
            self.load_appointments()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось удалить запись: {e.pgerror}")
        finally:
            if 'conn' in locals():
                cur.close()
                conn.close()

    def init_schedule_tab(self):
        schedule_tab = QWidget()
        schedule_tab.setStyleSheet("background-color: #212121;")
        layout = QVBoxLayout()
        self.calendar = QCalendarWidget()
        self.calendar.setStyleSheet("""
            QCalendarWidget {
                background-color: #2d2d2d;
                color: #e0e0e0;
                border: 1px solid #424242; /* Убираем белые границы */
            }
            QCalendarWidget QToolButton {
                background-color: #424242;
                color: #e0e0e0;
            }
            QCalendarWidget QMenu {
                background-color: #424242;
                color: #e0e0e0;
            }
            QCalendarWidget QSpinBox {
                background-color: #424242;
                color: #e0e0e0;
            }
            QCalendarWidget QWidget#qt_calendar_navigationbar {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, 
                    stop:0 #ab47bc, stop:1 #7b1fa2);
            }
            QCalendarWidget QAbstractItemView {
                background-color: #2d2d2d;
                color: #e0e0e0;
                selection-background-color: #26c6da;
                selection-color: #ffffff;
                border: none; /* Убираем возможные белые границы */
            }
            /* Стили для дней недели (горизонтальные заголовки) */
            QCalendarWidget QHeaderView::section:horizontal {
                background-color: #424242;
                color: #ffffff;
                padding: 5px;
                border: none;
                font-weight: bold;
            }
            /* Стили для номеров недель (вертикальные заголовки) */
            QCalendarWidget QHeaderView::section:vertical {
                background-color: #424242;
                color: #ffffff;
                padding: 5px;
                border: none;
                font-weight: bold;
            }
            /* Убираем белый фон у нестилизованных областей */
            QCalendarWidget QWidget {
                background-color: #2d2d2d;
                color: #e0e0e0;
            }
        """)
        self.calendar.clicked.connect(
            lambda: self.filter_schedule(selected_date=self.calendar.selectedDate().toString("yyyy-MM-dd")))
        self.status_filter_combo = QComboBox()
        self.status_filter_combo.addItems(["Все", "Запланировано", "Завершено", "Отменено", "Свободно"])
        self.status_filter_combo.setStyleSheet("""
            QComboBox {
                padding: 5px;
                border: 1px solid #424242;
                border-radius: 4px;
                background-color: #424242;
                color: #e0e0e0;
            }
            QComboBox:focus {
                border: 2px solid #26c6da;
            }
            QComboBox::drop-down {
                border: none;
                width: 20px;
            }
            QComboBox::down-arrow {
                image: none;
                background: #26c6da;
                width: 10px;
                height: 10px;
                border-radius: 2px;
            }
        """)
        self.status_filter_combo.currentTextChanged.connect(
            lambda text: self.filter_schedule(
                selected_date=self.calendar.selectedDate().toString("yyyy-MM-dd"),
                status_filter=text if text != "Все" else None
            )
        )
        self.schedule_table = QTableWidget()
        self.schedule_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.schedule_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        buttons_layout = QHBoxLayout()
        self.refresh_schedule_button = QPushButton("Обновить")
        self.refresh_schedule_button.clicked.connect(
            lambda: self.filter_schedule(
                selected_date=self.calendar.selectedDate().toString("yyyy-MM-dd"),
                status_filter=self.status_filter_combo.currentText() if self.status_filter_combo.currentText() != "Все" else None
            )
        )
        self.add_slot_button = QPushButton("Добавить слот")
        self.add_slot_button.clicked.connect(self.show_add_slot_dialog)
        buttons_layout.addWidget(QLabel("Фильтр по статусу:"))
        buttons_layout.addWidget(self.status_filter_combo)
        if self.user_role == "admin":
            buttons_layout.addWidget(self.add_slot_button)
        buttons_layout.addWidget(self.refresh_schedule_button)
        layout.addWidget(self.calendar)
        layout.addLayout(buttons_layout)
        layout.addWidget(self.schedule_table)
        schedule_tab.setLayout(layout)
        self.tab_widget.addTab(schedule_tab, "Расписание")
        self.filter_schedule(selected_date=self.calendar.selectedDate().toString("yyyy-MM-dd"))
    def show_add_slot_dialog(self):
        if self.user_role != "admin":
            QMessageBox.warning(self, "Ошибка", "Только администратор может добавлять слоты!")
            return
        dialog = AddScheduleSlotDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.filter_schedule(selected_date=self.calendar.selectedDate().toString("yyyy-MM-dd"))

    def filter_schedule(self, selected_date=None, status_filter=None):
        if not selected_date:
            selected_date = datetime.now().strftime("%Y-%m-%d")
        print(f"Debug: Filtering schedule for date={selected_date}, status_filter={status_filter}")
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            self.set_session_variables(cur)
            query = """
                SELECT s.date, s.time, 
                       CASE 
                           WHEN s.is_available THEN 'Свободно'
                           ELSE COALESCE(a.status, 'Запланировано')
                       END AS status,
                       c.full_name, 
                       sv.service_name
                FROM Schedule s
                LEFT JOIN Appointments a ON s.date = a.date AND s.time = a.time
                LEFT JOIN Clients c ON a.client_id = c.client_id
                LEFT JOIN Services sv ON a.service_id = sv.service_id
                WHERE s.date = %s
            """
            params = [selected_date]
            if status_filter:
                query += " AND (CASE WHEN s.is_available THEN 'Свободно' ELSE COALESCE(a.status, 'Запланировано') END) = %s"
                params.append(status_filter)
            if self.user_role == "client" and self.client_id and self.show_only_my_appointments:
                query += " AND (s.is_available = TRUE OR a.client_id = %s)"
                params.append(self.client_id)
            query += " ORDER BY s.time"
            cur.execute(query, params)
            schedule_data = cur.fetchall()
            print(f"Debug: Retrieved {len(schedule_data)} rows from schedule")
            formatted_data = []
            for row in schedule_data:
                if isinstance(row[1], time):
                    time_str = row[1].strftime("%H:%M")
                elif isinstance(row[1], str):
                    time_str = row[1][:5]
                else:
                    print(f"Debug: Unexpected type for time: {type(row[1])}, value = {row[1]}")
                    time_str = str(row[1])[:5] if row[1] else "00:00"
                formatted_data.append((row[0], time_str, row[2], row[3], row[4]))
            print(f"Debug: Formatted data = {formatted_data}")
            # Отключаем сигналы перед обновлением таблицы
            self.schedule_table.blockSignals(True)
            headers = ["Дата", "Время", "Статус", "Клиент", "Услуга"]
            self.display_data(self.schedule_table, formatted_data, headers)
            self.schedule_table.blockSignals(False)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            print(f"Debug: Database error in filter_schedule: {e.pgerror}")
            QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке расписания: {e.pgerror}")
        except Exception as e:
            print(f"Debug: Unexpected error in filter_schedule: {str(e)}")
            QMessageBox.critical(self, "Ошибка", f"Необработанная ошибка: {str(e)}")
    def init_statistics_tab(self):
            stats_tab = QWidget()
            layout = QVBoxLayout()
            buttons_layout = QHBoxLayout()
            self.show_chart_button = QPushButton("Показать диаграмму")
            self.hide_chart_button = QPushButton("Скрыть диаграмму")
            self.refresh_chart_button = QPushButton("Обновить диаграмму")
            self.refresh_stats_button = QPushButton("Обновить статистику")
            button_style = """
                QPushButton {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #ab47bc, stop:1 #7b1fa2);
                    color: #e0e0e0;
                    border: none;
                    padding: 5px 10px;
                    border-radius: 4px;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                        stop:0 #7b1fa2, stop:1 #ab47bc);
                }
            """
            self.show_chart_button.setStyleSheet(button_style)
            self.hide_chart_button.setStyleSheet(button_style)
            self.refresh_chart_button.setStyleSheet(button_style)
            self.refresh_stats_button.setStyleSheet(button_style)
            self.show_chart_button.clicked.connect(self.show_chart)
            self.hide_chart_button.clicked.connect(self.hide_chart)
            self.refresh_chart_button.clicked.connect(self.load_statistics)
            self.refresh_stats_button.clicked.connect(self.load_statistics)
            buttons_layout.addWidget(self.show_chart_button)
            buttons_layout.addWidget(self.hide_chart_button)
            buttons_layout.addWidget(self.refresh_chart_button)
            buttons_layout.addWidget(self.refresh_stats_button)
            self.stats_table = QTableWidget()
            self.stats_table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
            self.stats_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            self.figure, self.ax = plt.subplots()
            self.canvas = FigureCanvas(self.figure)
            self.canvas.setVisible(False)
            layout.addLayout(buttons_layout)
            layout.addWidget(self.stats_table)
            layout.addWidget(self.canvas)
            stats_tab.setLayout(layout)
            self.tab_widget.addTab(stats_tab, "Статистика")
            self.load_statistics()

    def load_statistics(self):
            try:
                conn = psycopg2.connect(
                    dbname="photo_studio",
                    user="postgres",
                    password="mklsnnst",
                    host="localhost",
                    port="5432"
                )
                cur = conn.cursor()
                self.set_session_variables(cur)
                cur.execute("""
                    SELECT s.service_name, COUNT(a.appointment_id) as appointment_count
                    FROM Services s
                    LEFT JOIN Appointments a ON s.service_id = a.service_id
                    GROUP BY s.service_name
                    ORDER BY appointment_count DESC
                """)
                stats_data = cur.fetchall()
                headers = ["Услуга", "Количество записей"]
                self.display_data(self.stats_table, stats_data, headers)
                self.ax.clear()
                services = [row[0] for row in stats_data]
                counts = [row[1] for row in stats_data]
                if sum(counts) == 0:
                    self.ax.text(0.5, 0.5, "Нет данных для отображения", horizontalalignment='center',
                                 verticalalignment='center', transform=self.ax.transAxes)
                    self.ax.set_axis_off()
                else:
                    self.ax.pie(counts, labels=services, autopct='%1.1f%%', startangle=90, textprops={'color': 'white'})
                    self.ax.axis('equal')
                    self.figure.set_facecolor('#2d2d2d')
                    self.ax.set_facecolor('#2d2d2d')
                self.canvas.draw()
                cur.close()
                conn.close()
            except psycopg2.Error as e:
                QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке статистики: {e.pgerror}")

    def show_chart(self):
            self.canvas.setVisible(True)
            self.show_chart_button.setEnabled(False)
            self.hide_chart_button.setEnabled(True)

    def hide_chart(self):
            self.canvas.setVisible(False)
            self.show_chart_button.setEnabled(True)
            self.hide_chart_button.setEnabled(False)

    def init_archive_tab(self):
            if self.user_role != "admin":
                return
            archive_tab = QWidget()
            layout = QVBoxLayout()
            self.archive_table = QTableWidget()
            self.archive_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
            self.archive_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
            buttons_layout = QHBoxLayout()
            self.refresh_archive_button = QPushButton("Обновить логи")
            self.refresh_archive_button.clicked.connect(self.load_archive)
            buttons_layout.addWidget(self.refresh_archive_button)
            layout.addLayout(buttons_layout)
            layout.addWidget(self.archive_table)
            archive_tab.setLayout(layout)
            self.tab_widget.addTab(archive_tab, "Архив")
            self.load_archive()

    def load_archive(self):
        try:
            conn = psycopg2.connect(
                dbname="photo_studio",
                user="postgres",
                password="mklsnnst",
                host="localhost",
                port="5432"
            )
            cur = conn.cursor()
            cur.execute("""
                SELECT 
                    archive_id, 
                    CASE 
                        WHEN table_name = 'appointments' THEN 'Записи'
                        WHEN table_name = 'schedule' THEN 'Расписание'
                        WHEN table_name = 'clients' THEN 'Клиенты'
                        WHEN table_name = 'services' THEN 'Услуги'
                        ELSE table_name 
                    END AS table_name,
                    CASE 
                        WHEN operation_type = 'INSERT' THEN 'Добавление'
                        WHEN operation_type = 'UPDATE' THEN 'Обновление'
                        WHEN operation_type = 'DELETE' THEN 'Удаление'
                        ELSE operation_type 
                    END AS operation_type,
                    old_data, 
                    new_data, 
                    changed_at
                FROM arhiv
                ORDER BY changed_at DESC
            """)
            archive_data = cur.fetchall()
            headers = ["ID", "Таблица", "Действие", "Старые данные", "Новые данные", "Дата изменения"]
            self.display_data(self.archive_table, archive_data, headers)
            cur.close()
            conn.close()
        except psycopg2.Error as e:
            QMessageBox.critical(self, "Ошибка", f"Ошибка при загрузке архива: {e.pgerror}")
    def set_session_variables(self, cursor):
        if self.user_role == "client" and self.client_id:
            cursor.execute("SET SESSION photo_studio.current_user_id = %s", (self.client_id,))
        else:
            cursor.execute("SET SESSION photo_studio.current_user_id TO DEFAULT")
        cursor.execute("SET SESSION photo_studio.current_user_role = %s", (self.user_role,))

    def display_data(self, table, data, headers):
        print(f"Debug: Displaying data in table, rows={len(data)}, headers={headers}")
        table.clear()
        table.setRowCount(0)
        table.setColumnCount(len(headers))
        table.setHorizontalHeaderLabels(headers)
        header = table.horizontalHeader()
        for i in range(len(headers)):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Stretch)
        table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        if not data:
            print("Debug: No data to display")
            return
        table.setRowCount(len(data))
        for row_idx, row_data in enumerate(data):
            if len(row_data) != len(headers):
                print(f"Debug: Row {row_idx} length mismatch: expected {len(headers)}, got {len(row_data)}")
                continue
            for col_idx, value in enumerate(row_data):
                if hasattr(self, 'schedule_table') and table == self.schedule_table and col_idx == 2:
                    item = QTableWidgetItem(str(value))
                    if value == "Свободно":
                        item.setBackground(QColor(0, 255, 0, 50))
                        item.setToolTip("Слот доступен для бронирования")
                    elif value == "Запланировано":
                        item.setBackground(QColor(255, 255, 0, 50))
                        item.setToolTip("Слот забронирован")
                    elif value == "Завершено":
                        item.setBackground(QColor(0, 0, 255, 50))
                        item.setToolTip("Слот завершен")
                    elif value == "Отменено":
                        item.setBackground(QColor(255, 0, 0, 50))
                        item.setToolTip("Слот отменен")
                elif hasattr(self, 'archive_table') and table == self.archive_table and col_idx == 2:
                    item = QTableWidgetItem(str(value))
                    if value == "Добавление":
                        item.setBackground(QColor(0, 255, 0, 50))
                    elif value == "Обновление":
                        item.setBackground(QColor(0, 0, 255, 50))
                    elif value == "Удаление":
                        item.setBackground(QColor(255, 0, 0, 50))
                elif hasattr(self, 'archive_table') and table == self.archive_table and col_idx in (3, 4):
                    if value:
                        try:
                            formatted_json = json.dumps(json.loads(value), indent=2, ensure_ascii=False)
                            item = QTableWidgetItem("JSON")
                            item.setToolTip(formatted_json)
                        except (ValueError, TypeError):
                            item = QTableWidgetItem(str(value))
                    else:
                        item = QTableWidgetItem("")
                else:
                    item = QTableWidgetItem(str(value) if value is not None else "")
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                table.setItem(row_idx, col_idx, item)
        print("Debug: Data displayed successfully")
if __name__ == '__main__':
    app = QApplication(sys.argv)
    login_dialog = LoginDialog()
    if login_dialog.exec() == QDialog.DialogCode.Accepted:
        user_role = login_dialog.user_role
        client_id = login_dialog.client_id
        try:
            window = MainWindow(user_role, client_id)
            window.show()
            sys.exit(app.exec())
        except Exception as e:
            print(f"Critical Error: {str(e)}")
            QMessageBox.critical(None, "Критическая ошибка", f"Произошла необработанная ошибка: {str(e)}")
    sys.exit(0)