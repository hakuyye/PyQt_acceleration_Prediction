# -*- coding: utf-8 -*-
"""
@Time ： 2024/10/21 10:02
@Auth ： 周瑞东 Ryan.Zhou
@File ：hardware_manager.py
"""
from utils.global_state import GlobalState
from hal.hal_excitation_power import HALExcitationPower
from hal.hal_e1680 import HALE1680
from hal.hal_serial import HALSerial

import threading

class HardwareManager:
    _instance = None  #单例模式，不管在哪里实例化对象，都指向同一个类
    _lock = threading.Lock() #信号锁

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(HardwareManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        if not hasattr(self, 'initialized'):
            self.initialized = True
            # 在这里初始化硬件 HAL 的相关属性和设置
            '''
            注意警报灯固定是COM4
            '''
            self.serial= HALSerial()  #实例化对象
            # self.sound_light_alarm = SoundLightAlarm()

            # 不再使用拉升传感器hal,改为das controller 2
            # self.position_sensor = HalPositionSensor()

            # self.__global_state = GlobalState()
            # self.exc_pwr = HALExcitationPower()
            # self.daq = HALE1680()

            # self.usb5631 = HalUSB5631()

            # print("Hardware HAL initialized.")

    