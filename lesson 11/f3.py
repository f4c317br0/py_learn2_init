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
                                      "<html><head/><body><p align=\"center\"><span style=\" font-size:14pt; font-weight:600;\">Итого</span></p></body></html>"))
        self.updateButton.setText(_translate("Form", "Обновить"))
