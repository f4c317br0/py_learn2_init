import sys
import sqlite3
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QComboBox, QPushButton, QTableWidget, QTableWidgetItem


class MyWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Фильмы")
        self.resize(600, 400)
        self.connection = sqlite3.connect("films_db.sqlite")
        self.cursor = self.connection.cursor()
        layout = QVBoxLayout()
        self.parameterSelection = QComboBox()
        layout.addWidget(self.parameterSelection)
        self.queryButton = QPushButton("Показать фильмы")
        self.queryButton.clicked.connect(self.show_films)
        layout.addWidget(self.queryButton)
        self.tableWidget = QTableWidget()
        self.tableWidget.setColumnCount(3)
        self.tableWidget.setHorizontalHeaderLabels(["Название", "Жанр", "Год выпуска"])
        layout.addWidget(self.tableWidget)
        self.load_genres()
        self.setLayout(layout)
        self.show_films()

    def load_genres(self):
        self.cursor.execute("SELECT id, title FROM genres ORDER BY id")
        genres = self.cursor.fetchall()
        self.parameterSelection.addItem("Все жанры", None)
        for genre_id, genre_title in genres:
            self.parameterSelection.addItem(genre_title, genre_id)

    def show_films(self):
        genre_id = self.parameterSelection.currentData()
        if genre_id is None:
            self.cursor.execute("""
                SELECT title, genre, year
                FROM Films
                ORDER BY id
            """)
        else:
            self.cursor.execute("""
                SELECT title, genre, year
                FROM Films
                WHERE genre = ?
                ORDER BY id
            """, (genre_id,))
        films = self.cursor.fetchall()
        self.tableWidget.setRowCount(len(films))
        for row, film in enumerate(films):
            for column, value in enumerate(film):
                self.tableWidget.setItem(row, column, QTableWidgetItem(str(value)))

    def closeEvent(self, event):
        self.connection.close()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MyWidget()
    window.show()
    sys.exit(app.exec())
