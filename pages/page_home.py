# -*- coding: utf-8 -*-
"""
@Time ： 2024/12/11 16:19
@Auth ： 周瑞东 Ryan.Zhou
@File ：page_inspect.py
"""

from PyQt5.QtCore import QObject, pyqtSignal, Qt, pyqtSlot
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGraphicsRectItem, QFileDialog, QMessageBox
from ui.page_home_ui import Ui_Form
from utils.global_state import GlobalState


class SignalsInspect(QObject):
    test = pyqtSignal(str)
    clear_count=pyqtSignal()


class PageHomeUI(QWidget, Ui_Form):
    def __init__(self):
        # 使用 uic 动态加载 .ui 文件
        super().__init__()
        self.setupUi(self)


class PageHome(QWidget):
    def __init__(self):
        super(PageHome, self).__init__()

        self.__init_instance_var()

        self.__restore_settings()

        # self.init_page_state()

        self.__connect()

    def init_page_state(self):
        pass

    def __init_instance_var(self):
        self.__gs = GlobalState()
        self.ui = PageHomeUI()
        self.signals = SignalsInspect()

    def __restore_settings(self):
        pass

    def __connect(self):
       pass

