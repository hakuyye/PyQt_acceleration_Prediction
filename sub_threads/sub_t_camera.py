# -*- coding: utf-8 -*-
"""
@Time ： 2025/5/7 11:35
@Auth ： 周瑞东 Ryan.Zhou
@File ：sub_t_camera.py
"""
import time

import numpy as np
from PyQt5.QtCore import QThread, pyqtSignal, QObject, pyqtSlot
from PyQt5.QtGui import QImage
import cv2


class ThreadCamera(QObject):
    frame_data = pyqtSignal(np.ndarray)

    progress = pyqtSignal(int)
    finished = pyqtSignal()

    def __init__(self, rtsp_url):
        super().__init__()
        self.rtsp_url = rtsp_url

        self.is_paused = False
        self.is_killed = False
        self.is_running = False

    @pyqtSlot()
    def run(self):
        self.is_running = True
        while self.is_running:
            print("Trying to connect to stream...")
            cap = cv2.VideoCapture(self.rtsp_url)
            if not cap.isOpened():
                print("RTSP open failed, retrying in 2s")
                time.sleep(2)
                continue

            failed_count = 0
            while self.is_running and cap.isOpened():
                ret, frame = cap.read()
                if ret:
                    self.frame_data.emit(frame)
                    failed_count = 0  # reset on success
                else:
                    print("Read failed, count:", failed_count)
                    failed_count += 1
                    time.sleep(0.2)

                if failed_count > 10:
                    print("Too many failures, reconnecting...")
                    break  # Break inner loop to reconnect

        cap.release()
        self.finished.emit()
        # cap = cv2.VideoCapture(self.rtsp_url)
        #     ret, frame = cap.read()
        #     if ret:
        #         frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        #         h, w, ch = frame.shape
        #         bytes_per_line = ch * w
        #         img = QImage(frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
        #         self.frame_data.emit(img)
        #     else:
        #         # 读取失败，短暂休眠或重连策略
        #         self.msleep(100)

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_running = False