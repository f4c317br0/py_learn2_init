import sys
import csv
import random
from PyQt6.QtWidgets import QApplication, QWidget, QTableWidgetItem, QHeaderView
from PyQt6.QtGui import QColor
from PyQt6 import QtCore, QtWidgets


class Ui_Form(object):
    def setupUi(self, Form):
        Form.setObjectName("Form")
        Form.resize(693, 542)
        self.tableWidget = QtWidgets.QTableWidget(parent=Form)
        self.tableWidget.setGeometry(QtCore.QRect(10, 10, 681, 491))
        self.tableWidget.setObjectName("tableWidget")
        self.tableWidget.setColumnCount(0)
        self.tableWidget.setRowCount(0)
        self.label = QtWidgets.QLabel(parent=Form)
        self.label.setGeometry(QtCore.QRect(310, 500, 121, 31))
        self.label.setObjectName("label")
        self.total = QtWidgets.QLineEdit(parent=Form)
        self.total.setGeometry(QtCore.QRect(420, 510, 261, 22))
        self.total.setObjectName("total")
        self.updateButton = QtWidgets.QPushButton(parent=Form)
        self.updateButton.setGeometry(QtCore.QRect(10, 510, 161, 28))
        self.updateButton.setObjectName("updateButton")

        self.retranslateUi(Form)
        QtCore.QMetaObject.connectSlotsByName(Form)

    def retranslateUi(self, Form):
        _translate = QtCore.QCoreApplication.translate
        Form.setWindowTitle(_translate("Form", "Form"))
        self.label.setText(_translate("Form",
                                      "<html><head/><body><p align=\"center\">"
                                      "<span style=\" "
                                      "font-size:14pt; font-weight:600;\">Итого</span></p></body></html>"))
        self.updateButton.setText(_translate("Form", "Обновить"))


class Expensive(QWidget, Ui_Form):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.load_csv()
        self.total.setReadOnly(True)
        self.total.setText('0')
        self.tableWidget.itemChanged.connect(self.calculate_total)
        self.updateButton.clicked.connect(self.update_colors)

    def load_csv(self):
        self.total.setText('0')
        with open('price.csv', encoding='utf-8-sig', newline='') as f:
            reader = list(csv.reader(f, delimiter=';'))
        headers = reader[0]
        rows = reader[1:]
        rows.sort(key=lambda x: int(x[1]), reverse=True)
        self.tableWidget.setRowCount(len(rows))
        self.tableWidget.setColumnCount(3)
        self.tableWidget.setHorizontalHeaderLabels(headers + ['Количество'])
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                item = QTableWidgetItem(value)
                self.tableWidget.setItem(r, c, item)
            self.tableWidget.setItem(r, 2, QTableWidgetItem('0'))
        self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.tableWidget.horizontalHeader().setStretchLastSection(True)
        self.update_colors()

    def update_colors(self):
        for r in range(self.tableWidget.rowCount()):
            for c in range(self.tableWidget.columnCount()):
                self.tableWidget.item(r, c).setBackground(QColor(255, 255, 255))
        for r in range(min(5, self.tableWidget.rowCount())):
            color = QColor(random.randint(0, 255), random.randint(0, 255), random.randint(0, 255))
            for c in range(self.tableWidget.columnCount()):
                self.tableWidget.item(r, c).setBackground(color)

    def calculate_total(self):
        total = 0

        for r in range(self.tableWidget.rowCount()):
            price = int(self.tableWidget.item(r, 1).text())
            count = int(self.tableWidget.item(r, 2).text())

            total += price * count if count > 0 else 0

        self.total.setText(str(total))


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = Expensive()
    window.show()
    sys.exit(app.exec())
