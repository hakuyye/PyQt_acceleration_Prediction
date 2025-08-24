# -*- coding: utf-8 -*-
"""
@Time ： 2024/12/9 14:59
@Auth ： 周瑞东 Ryan.Zhou
@File ：hal_serial.py
"""
import time

from utils.global_state import GlobalState
import subprocess
import socket


class HALE1680:
    _instance = None

    def __new__(cls):
        """确保只有一个串口实例"""
        if cls._instance is None:
            cls._instance = super(HALE1680, cls).__new__(cls)
            cls._instance.__gs = GlobalState()
        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):  # 确保只初始化一次
            self.tcp_socket = None
            self._initialized = True

    def check_pingable(self):
        ip_addr_src = self.__gs.e1682.ip_addr_src
        ip_addr_des = self.__gs.e1682.ip_addr_des

        # 使用 subprocess 调用系统 ping 命令
        try:
            # output = subprocess.check_output(["ping", "-c", "1", ip_address], stderr=subprocess.STDOUT,
            #                                  universal_newlines=True)
            output = subprocess.check_output(
                ["ping", "-n", "1", "-S", ip_addr_src, ip_addr_des],
                stderr=subprocess.STDOUT,
                universal_newlines=True
            )
            if "TTL=" in output:
                # print("ping 成功")
                return True  # ping 成功
            else:
                # print("ping 失败")
                return False  # ping 失败
        except subprocess.CalledProcessError:
            # print("ping 失败")
            return False  # ping 失败

    def socket_create(self):
        # 创建socket
        try:
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, self.__gs.e1682.RECV_BUF_SIZE)
            self.tcp_socket.settimeout(0.5)  # 设置1秒超时
            self.tcp_socket.connect(
                (self.__gs.e1682.ip_addr_des, int(self.__gs.e1682.tcp_port)))
        except Exception as ret:
            print(f"tcp socket创建出错：{ret}")
            return False
        else:
            return self.tcp_socket

    def socket_close(self):
        try:
            self.tcp_socket.close()
        except Exception as ret:
            print(f"tcp socket关闭出错：{ret}")
            return False
        else:
            return True

    def init_and_start(self):
        if self.__gs.e1682.e1682_is_pingable:
            # 初始化采集卡，发送开始采集命令
            # 7.14 数字DIO控制，DO0输出高电平，供出发DI使用
            self.tcp_socket.send(b'\xAA\x55\x08\xB0\xA4\x01\x55\xAA')
            time.sleep(0.1)

            # 7.11，模拟输入范围设置，即量程
            self.tcp_socket.send(b'\xAA\x55\x09\xE2\xA3\x01\x01\x55\xAA')
            self.__gs.e1682.range_mark = 1
            time.sleep(0.1)

            # 7.12，采样率设置
            # Freq_value = self.ui.le_freq_value.text()  # 获取控件输入数据
            Freq_value = self.__gs.e1682.freq_value_input
            Fvalue = (int(Freq_value)).to_bytes(length=2, byteorder="little")  # 获取输入采样率控制字
            self.tcp_socket.send(b'\xAA\x55\x0A\xD0\xA3' + Fvalue + b'\x01\x55\xAA')
            time.sleep(0.1)

            # 7.1 启动8通道采集
            # Length_value = self.ui.ACQ_Length.text()  # 获取控件输入数据，输入0表示无限采集，无长度限制
            Length_value = self.__gs.e1682.length_value_input
            Length = (int(Length_value)).to_bytes(length=4, byteorder="little")  # 获取输入采集长度（帧数）
            self.tcp_socket.send(b'\xAA\x55\x0B\x11\xA1' + Length + b'\x55\xAA')  # 以16进制发送

    def stop(self):
        if self.__gs.e1682.e1682_is_running:
            # 控制采集卡停止采集数据
            try:
                self.tcp_socket.send(b'\xAA\x55\x07\x05\xA5\x55\xAA')
            except Exception as ret:
                print(f"e1682 stop error:{ret}")
