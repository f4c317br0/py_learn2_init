import sys
import csv
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton, QTableWidget, \
    QTableWidgetItem, QMessageBox, QHeaderView
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor


class OlympResultWin(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Результаты олимпиады")
        self.resize(900, 600)
        self.data = []
        self.load_data()
        self.init_ui()

    def load_data(self):
        try:
            with open("rez.csv", encoding="utf-8-sig", newline="") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    login_parts = row["login"].split("-")
                    name_parts = row["user_name"].split()
                    self.data.append({
                        "school": login_parts[2],
                        "class": login_parts[3],
                        "surname": name_parts[3],
                        "score": int(row["Score"])
                    })

        except FileNotFoundError:
            QMessageBox.critical(self, "Ошибка", "Файл rez.csv не найден!")

    def init_ui(self):
        main_layout = QVBoxLayout()
        filters_layout = QHBoxLayout()
        self.schools = QComboBox()
        self.schools.setObjectName("schools")
        self.schools.addItem("Все")
        schools_list = sorted({participant["school"] for participant in self.data})
        self.schools.addItems(schools_list)
        self.classes = QComboBox()
        self.classes.setObjectName("classes")
        self.classes.addItem("Все")
        self.update_classes()
        self.schools.currentIndexChanged.connect(self.update_classes)
        self.resultButton = QPushButton("Показать результаты")
        self.resultButton.setObjectName("resultButton")
        self.resultButton.clicked.connect(self.apply_filters)
        filters_layout.addWidget(self.schools)
        filters_layout.addWidget(self.classes)
        filters_layout.addWidget(self.resultButton)
        main_layout.addLayout(filters_layout)
        self.tableWidget = QTableWidget()
        self.tableWidget.setObjectName("tableWidget")
        self.tableWidget.setColumnCount(2)
        self.tableWidget.setHorizontalHeaderLabels(["Фамилия", "Результат"])
        self.tableWidget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tableWidget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        main_layout.addWidget(self.tableWidget)
        self.setLayout(main_layout)
        self.apply_filters()

    def update_classes(self):
        selected_school = self.schools.currentText()
        self.classes.blockSignals(True)
        self.classes.clear()
        self.classes.addItem("Все")
        available_classes = set()
        for participant in self.data:
            if (selected_school == "Все"
                    or participant["school"] == selected_school):
                available_classes.add(participant["class"])
        self.classes.addItems(sorted(available_classes))
        self.classes.setCurrentIndex(0)
        self.classes.blockSignals(False)

    def apply_filters(self):
        selected_school = self.schools.currentText()
        selected_class = self.classes.currentText()

        filtered_data = []
        for participant in self.data:
            if (selected_school != "Все"
                    and participant["school"] != selected_school):
                continue
            if (selected_class != "Все"
                    and participant["class"] != selected_class):
                continue
            filtered_data.append(participant)
        sorted_scores = sorted({p["score"] for p in filtered_data}, reverse=True)
        places = {}
        for index, score in enumerate(sorted_scores):
            places[score] = index + 1
        colors = {
            1: QColor("#CCCC00"),
            2: QColor("#B5B5BD"),
            3: QColor("#9C5221")
        }
        self.tableWidget.setRowCount(len(filtered_data))
        for row_index, participant in enumerate(filtered_data):
            surname_item = QTableWidgetItem(participant["surname"])
            score_item = QTableWidgetItem(str(participant["score"]))
            score_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            place = places[participant["score"]]
            if place in colors:
                surname_item.setBackground(colors[place])
                score_item.setBackground(colors[place])
            self.tableWidget.setItem(row_index, 0, surname_item)
            self.tableWidget.setItem(row_index, 1, score_item)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = OlympResultWin()
    window.show()
    sys.exit(app.exec())
