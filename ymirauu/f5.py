import sys
import csv
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QTableWidget, QTableWidgetItem, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor


class TitanicSearch(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Пассажиры Титаника")
        self.resize(1000, 600)
        self.data = []
        self.load_data()
        self.init_ui()

    def load_data(self):
        with open("titanic.csv", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            for row in reader:
                self.data.append(row)

    def init_ui(self):
        layout = QVBoxLayout()
        self.searchEdit = QLineEdit()
        self.searchEdit.setObjectName("searchEdit")
        self.searchEdit.setPlaceholderText("Введите имя пассажира...")
        self.searchEdit.textChanged.connect(self.search)
        layout.addWidget(self.searchEdit)
        self.resultTable = QTableWidget()
        self.resultTable.setObjectName("resultTable")
        headers = [
            "PassengerID",
            "Name",
            "PClass",
            "Age",
            "Sex",
            "Survived",
            "SexCode"
        ]
        self.resultTable.setColumnCount(len(headers))
        self.resultTable.setHorizontalHeaderLabels(headers)
        self.resultTable.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.resultTable.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.resultTable.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.resultTable)
        self.setLayout(layout)
        self.search("")

    def search(self, text):
        text = text.lower()
        if len(text) < 3:
            filtered_data = self.data
        else:
            filtered_data = [row for row in self.data if text in row["Name"].lower()]
        self.resultTable.setRowCount(len(filtered_data))
        for row_index, passenger in enumerate(filtered_data):
            for column_index, header in enumerate(self.data[0].keys()):
                item = QTableWidgetItem(passenger[header])
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if passenger["Survived"] == "1":
                    item.setBackground(QColor("#00FF00"))
                else:
                    item.setBackground(QColor("#FF0000"))
                self.resultTable.setItem(row_index, column_index, item)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = TitanicSearch()
    window.show()
    sys.exit(app.exec())
