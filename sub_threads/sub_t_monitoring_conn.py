# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/25 11:11
@Auth ： 周瑞东 Ryan.Zhou
@File ：sub_t_monitoring_conn.py
"""
import time


from PyQt5.QtCore import QObject, pyqtSignal, QRunnable, QThread, pyqtSlot
from utils.global_state import GlobalState
from hal.hardware_manager import HardwareManager


class ThreadMonitoringConn(QObject):
    ping_result_usb5631 = pyqtSignal(bool)
    ping_result_e1682 = pyqtSignal(bool)

    # 励磁电源控制端口
    serial_find_result = pyqtSignal(bool)
    # 电源是否开机
    power_is_connected = pyqtSignal(bool)
    # 电源工作参数
    power_states = pyqtSignal(dict, float, float)

    update_navi_time = pyqtSignal()
    coil_temp = pyqtSignal(float)

    progress = pyqtSignal(int)
    finished = pyqtSignal()

    def __init__(self):
        super(ThreadMonitoringConn, self).__init__()
        self.__gs = GlobalState()
        self.is_paused = False
        self.is_killed = False
        self.is_running = False
        # self.ip_addr_des = ip_addr_des
        # self.ip_addr_src = ip_addr_src
        self.__hal = HardwareManager()

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_running = False

    @pyqtSlot()
    def run(self):
        self.is_running = True

        while self.is_running:

            while self.is_paused:#线程挂起
                time.sleep(0)

            self.update_navi_time.emit()#该线程每隔1s发送一次数据

            QThread.msleep(1000)  # 使用 QThread.msleep 延时 1 秒

        self.finished.emit()
