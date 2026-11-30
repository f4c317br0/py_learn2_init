import sys
import csv
from itertools import cycle
from html import escape
from PyQt6.QtWidgets import QApplication, QMainWindow, QWidget, QVBoxLayout, QLineEdit, QTextBrowser


class CatBreeds(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Котики")
        self.resize(1000, 540)
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        self.lineEdit = QLineEdit()
        self.lineEdit.setObjectName("lineEdit")
        layout.addWidget(self.lineEdit)
        self.textBrowser = QTextBrowser()
        self.textBrowser.setObjectName("textBrowser")
        layout.addWidget(self.textBrowser)
        self.colors = ["Cornsilk", "BlanchedAlmond", "Bisque", "NavajoWhite", "Wheat", "BurlyWood", "Tan"]
        self.cats = []
        with open('cat_breeds.csv', encoding="utf-8-sig") as file:
            reader = csv.DictReader(file, delimiter=";")
            self.cats = list(reader)
        self.lineEdit.textChanged.connect(self.write)

    def write(self):
        text = self.lineEdit.text().casefold()
        result = []
        color_cycle = cycle(self.colors)
        for cat in self.cats:
            breed = cat["Breed"]
            if text in breed.casefold():
                color = next(color_cycle)
                values = list(cat.values())
                values = [escape(value) for value in values]
                values[0] = f"<b>{values[0]}</b>"
                line = ", ".join(values)
                result.append(f'<p style="background:{color}">'f'{line}</p>')
        self.textBrowser.setHtml("".join(result))


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = CatBreeds()
    window.show()
    sys.exit(app.exec())
