import sys
import csv
import io

from PyQt6.QtWidgets import QApplication, QMainWindow, QTextBrowser, QFileDialog, QMessageBox

from PyQt6.QtGui import QAction


class ClosestStars(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ближайшие звёзды")
        self.resize(750, 540)
        self.text = ""
        self.text_browser = QTextBrowser(self)
        self.setCentralWidget(self.text_browser)
        self.create_menu()

    def create_menu(self):
        file_menu = self.menuBar().addMenu("Файл")
        open_action = QAction("Открыть", self)
        open_action.triggered.connect(self.load_file)
        file_menu.addAction(open_action)
        save_action = QAction("Сохранить", self)
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        choice_menu = self.menuBar().addMenu("Выбор")
        spectral_menu = choice_menu.addMenu("Спектральный класс")

        for letter in "OBAFGKM":
            action = QAction(letter, self)
            action.triggered.connect(lambda checked=False, x=letter: self.filter_spectral(x))
            spectral_menu.addAction(action)
        distance_menu = choice_menu.addMenu("Расстояние")
        distances = [("до 10", 10), ("до 20", 20), ("до 30", 30), ("свыше 30", 31)]
        for title, value in distances:
            action = QAction(title, self)
            action.triggered.connect(lambda checked=False, v=value, t=title: self.filter_distance(v, t))
            distance_menu.addAction(action)

    def load_file(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Открыть файл", "", "CSV files (*.csv);;All files (*)")
        if not filename:
            return
        try:
            with open(filename, encoding="utf-8-sig") as file:
                self.text = file.read()
        except OSError as error:
            QMessageBox.warning(self, "Ошибка", f"Не удалось открыть файл:\n{error}")
            return
        self.text_browser.clear()

    def save_file(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Сохранить результат", "",
                                                  "HTML files (*.html);;Text files (*.txt)")
        if not filename:
            return
        try:
            if filename.lower().endswith(".txt"):
                content = self.text_browser.toPlainText()
            else:
                content = self.text_browser.toHtml()
            with open(filename, "w", encoding="utf-8") as file:
                file.write(content)
        except OSError as error:
            QMessageBox.warning(self, "Ошибка", f"Не удалось сохранить файл:\n{error}")

    def get_stars(self):
        if not self.text:
            return []
        reader = csv.DictReader(io.StringIO(self.text), delimiter=";")
        return list(reader)

    def show_stars(self, title, stars):
        def get_name(star):
            name = star["Star Designation"].strip()
            component = star["Component"].strip()
            if component:
                name += " " + component
            return name

        stars.sort(key=get_name)
        html = f"<h3>{title}</h3>"
        for star in stars:
            html += f"<p>{get_name(star)}</p>"
        self.text_browser.setHtml(html)

    def filter_spectral(self, letter):
        stars = self.get_stars()
        result = []
        for star in stars:
            spectral_class = star["Stellar Class"].strip()
            if spectral_class and spectral_class[0].upper() == letter:
                result.append(star)
        self.show_stars(f"Спектральный класс {letter}", result)

    def filter_distance(self, limit, title):
        stars = self.get_stars()
        result = []
        for star in stars:
            try:
                distance = float(star["Distance (Light-years)"])
            except (ValueError, TypeError):
                continue
            if limit == 10 and distance <= 10:
                result.append(star)
            elif limit == 20 and distance <= 20:
                result.append(star)
            elif limit == 30 and distance <= 30:
                result.append(star)
            elif limit == 31 and distance > 30:
                result.append(star)
        self.show_stars(f"Расстояние {title}", result)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = ClosestStars()
    window.show()
    sys.exit(app.exec())
