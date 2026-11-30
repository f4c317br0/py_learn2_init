from PyQt6 import QtCore, QtWidgets


class Ui_Form(object):
    def setupUi(self, Form):
        Form.setObjectName("Form")
        Form.resize(415, 457)
        self.button = QtWidgets.QPushButton(parent=Form)
        self.button.setGeometry(QtCore.QRect(90, 20, 201, 51))
        self.button.setObjectName("button")
        self.text_field = QtWidgets.QTextBrowser(parent=Form)
        self.text_field.setGeometry(QtCore.QRect(10, 80, 401, 371))
        self.text_field.setObjectName("text_field")

        self.retranslateUi(Form)
        QtCore.QMetaObject.connectSlotsByName(Form)

    def retranslateUi(self, Form):
        _translate = QtCore.QCoreApplication.translate
        Form.setWindowTitle(_translate("Form", "Form"))
        self.button.setText(_translate("Form", "Загрузить строки"))
