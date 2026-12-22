import sys
import sqlite3
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QFormLayout, QLabel, QComboBox, QLineEdit, QPushButton


class MyWidget(QWidget):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Поиск фильмов")
        self.resize(500, 350)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.parameterSelection = QComboBox()
        self.parameterSelection.addItems(["Год выпуска", "Название", "Продолжительность"])
        layout.addWidget(QLabel("Параметр поиска:"))
        layout.addWidget(self.parameterSelection)
        self.queryLine = QLineEdit()
        self.queryLine.setPlaceholderText("Введите значение для поиска")
        layout.addWidget(self.queryLine)
        self.queryButton = QPushButton("Найти")
        self.queryButton.clicked.connect(self.search_film)
        layout.addWidget(self.queryButton)
        result_layout = QFormLayout()

        self.idEdit = QLineEdit()
        self.titleEdit = QLineEdit()
        self.yearEdit = QLineEdit()
        self.genreEdit = QLineEdit()
        self.durationEdit = QLineEdit()

        self.idEdit.setReadOnly(True)
        self.titleEdit.setReadOnly(True)
        self.yearEdit.setReadOnly(True)
        self.genreEdit.setReadOnly(True)
        self.durationEdit.setReadOnly(True)

        result_layout.addRow("ID:", self.idEdit)
        result_layout.addRow("Название:", self.titleEdit)
        result_layout.addRow("Год выпуска:", self.yearEdit)
        result_layout.addRow("Жанр:", self.genreEdit)
        result_layout.addRow("Продолжительность:", self.durationEdit)
        layout.addLayout(result_layout)
        self.errorLabel = QLabel()
        layout.addWidget(self.errorLabel)
        self.setLayout(layout)

    def search_film(self):
        self.errorLabel.clear()
        self.idEdit.clear()
        self.titleEdit.clear()
        self.yearEdit.clear()
        self.genreEdit.clear()
        self.durationEdit.clear()
        value = self.queryLine.text().strip()
        if not value:
            self.errorLabel.setText("Неправильный запрос")
            return
        parameter = self.parameterSelection.currentText()
        if parameter == "Год выпуска":
            column = "year"
            try:
                value = int(value)
            except ValueError:
                self.errorLabel.setText("Неправильный запрос")
                return
        elif parameter == "Название":
            column = "title"
        else:
            column = "duration"
            try:
                value = int(value)
            except ValueError:
                self.errorLabel.setText("Неправильный запрос")
                return
        try:
            connection = sqlite3.connect("films_db.sqlite")
            cursor = connection.cursor()
            query = f"""
                SELECT
                    id,
                    title,
                    year,
                    genre,
                    duration
                FROM Films
                WHERE {column} = ?
                ORDER BY id
                LIMIT 1
            """
            cursor.execute(query, (value,))
            result = cursor.fetchone()
            connection.close()
            if result is None:
                self.errorLabel.setText("Ничего не найдено")
                return
            self.idEdit.setText(str(result[0]))
            self.titleEdit.setText(str(result[1]))
            self.yearEdit.setText(str(result[2]))
            self.genreEdit.setText(str(result[3]))
            if result[4] is not None:
                self.durationEdit.setText(str(result[4]))
        except sqlite3.Error:
            self.errorLabel.setText("Неправильный запрос")


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MyWidget()
    window.show()
    sys.exit(app.exec())
