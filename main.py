# -*- mode: python ; coding: utf-8 -*-
import sys

from PyQt5.QtCore import QThreadPool, QDateTime, Qt
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QMessageBox, QStatusBar, QLabel

from controllers.controller_core import ControllerCore
from pages.page_database import PageDatabase

from ui.main_frame_ui import Ui_MainWindow

from hal.hardware_manager import HardwareManager
'''
sub threads
'''
# from sub_threads.sub_t_monitoring_conn import *

'''
utils
'''
from utils.signals_controller import SignalsController
from utils.global_state import GlobalState
from utils.ui_loader import UILoader
'''
pages
'''
from pages.page_home import PageHome
from pages.page_about import PageAbout
from pages.page_database import PageDatabase





class MainWindow(QMainWindow, Ui_MainWindow):
    def __init__(self):
        super(MainWindow, self).__init__()
        self.setupUi(self)
        # 设置窗口的固定大小为 1920x1080
        # self.setFixedSize(960, 360)

        self.__init_instance_var()

        self.__restore_settings()

        self.__load_pages_controllers()#加载页面

        # 连接各模块信号
        self.signals_controller = SignalsController(self.pages, self.controllers)#pages是一个字典类型
        self.signals_controller.connect_signals()

        self.__init_all_pages_controllers()

        self.__init_software_state()


    def __restore_settings(self):
        pass

    def __init_all_pages_controllers(self):
        """
        page和controller的init，次序应该是，首先初始化页面，再初始化ctrl
        """
        for page in self.pages.values():
            page.init_page_state()

        for ctrl in self.controllers.values():
            ctrl.init_ctrl_state()

    def __init_instance_var(self):
        self.__gs = GlobalState()
        self.__hal = HardwareManager()
        self.threadpool = QThreadPool()

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)

        # main界面需要被子模块操作的控件，传入子模块
        self.dict_main_widgets = {
            "lb_disp_navi_time": self.lb_disp_navi_time,#ui界面的控件
            "lb_disp_navi_date": self.lb_disp_navi_date,
        }

    def __load_pages_controllers(self):
        # 初始化主框架下各个页面
        self.pages = {
            "page_home": PageHome(),
            "page_about":PageAbout(),
            "page_data":PageDatabase(),
            # ...
        }

        # 加载各模块界面
        self.ui_loader = UILoader(self.stackedWidget)
        self.ui_loader.load_ui(self.pages, 0)

        self.controllers = {
            "ctrl_core": ControllerCore(self.dict_main_widgets),
            # "test": ""
        }

    @property
    def page_home(self):
        return self.pages["page_home"]

    def __init_software_state(self):
        # 连接页面切换按钮
        self.pb_navi_home.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(0))
        self.pb_navi_about.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(1))
        self.pb_navi_homework.clicked.connect(lambda: self.stackedWidget.setCurrentIndex(2))

        self.pages["page_data"].signals.messageBox.connect(lambda message:QMessageBox.warning(self, "警告", message))
        self.controllers["ctrl_core"].t_mqtt_conn.showMessage.connect(lambda message:self.status_bar.showMessage(message, 3000) )

        self.pb_quit.clicked.connect(self.closeEvent)

        self.pb_navi_home.setChecked(True)


    def closeEvent(self, event):
        reply = QMessageBox.question(self, '确认关闭', '确定要关闭程序吗？', QMessageBox.Yes | QMessageBox.No,
                                     QMessageBox.No)

        if reply == QMessageBox.Yes:

            if "monitor_conn" in self.controllers["ctrl_core"].dict_thread_pool:
                if self.controllers["ctrl_core"].dict_thread_pool["monitor_conn"]["thread"].isRunning():
                    self.controllers["ctrl_core"].thread_stop("monitor_conn")

            if "mqtt_conn" in self.controllers["ctrl_core"].dict_thread_pool:
                if self.controllers["ctrl_core"].dict_thread_pool["mqtt_conn"]["thread"].isRunning():
                    self.controllers["ctrl_core"].thread_stop("mqtt_conn")

            if "model_conn" in self.controllers["ctrl_core"].dict_thread_pool:
                if self.controllers["ctrl_core"].dict_thread_pool["model_conn"]["thread"].isRunning():
                    self.controllers["ctrl_core"].thread_stop("model_conn")

            app = QApplication.instance()
            app.quit()

        else:
            # 如果没有event，则是“退出程序”按钮按下
            if not event:
                return
            # 如果event是true，则是用户点击了右上角关闭按钮
            else:
                event.ignore()


if __name__ == '__main__':
    app = QApplication(sys.argv)

    window = MainWindow()

    window.showMaximized()
    # window.showFullScreen()

    app.exec_()

# from PyQt5.QtCore import QDate
# self.dateEdit.setDate(QDate.currentDate())
# self.dateEdit_2.setDate(QDate.currentDate())