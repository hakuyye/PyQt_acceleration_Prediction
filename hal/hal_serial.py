# -*- coding: utf-8 -*-
"""
@Time ： 2024/10/21 10:02
@Auth ： 周瑞东 Ryan.Zhou
@File ：hardware_manager.py
"""
from utils.global_state import GlobalState
import threading
import serial
import serial.tools.list_ports

class HALSerial:
    _instance = None #类似私有变量，但并非强制私有
    _lock = threading.Lock()#互斥锁

    def __new__(cls, *args, **kwargs):#一个特殊的静态方法,比 __init__ 更早执行
        if cls._instance is None:
            cls._instance = super(HALSerial, cls).__new__(cls)
            cls._instance.__gs=GlobalState()

        return cls._instance

    def __init__(self):
        if not hasattr(self, '_initialized'):  # 确保只初始化一次
            # 串口句柄
            self.handler_serial = False
            # 串口名称，例如:"COM7"
            self.port_name = False
            self._initialized = True

    # 监控串口是否正常，返回 True 或 False
    def monitor_connection(self):
        with self._lock:
            # 1、如果已经有连接，则监控连接状态
            if self.handler_serial and self.handler_serial.is_open:
                # 串口正常连接时，只需检测是否已断开
                try:
                    self.handler_serial.in_waiting  # 尝试访问，若失败则判断为断开
                except serial.SerialException:
                    # print(f" 串口断开")
                    self.disconnect()
                    return False
                else:
                    return self.port_name
            # 2、若未连接，则查找目标端口
            else:
                self.port_name = self.find_target_port()
                return self.port_name

    def disconnect(self):
        # with self._lock:
        if self.handler_serial and self.handler_serial.is_open:
            self.handler_serial.close()
            self.handler_serial = False
            self.port_name = False

    def find_target_port(self):
        """查找目标串口设备的端口号"""
        ports = serial.tools.list_ports.comports()
        for port in ports:
            if port.vid == 4292 and port.pid == 60000:#1027 24577 4292 60000
                # print(f"Successfully detected serial port > {port.device}")
                return port.device  # 返回端口号
        # print(f"No serial port with the specified serial number detected !!!")
        return False

    def close(self):
        """关闭串口"""
        if self.handler_serial and self.handler_serial.is_open:
            self.handler_serial.close()
            self.handler_serial=False
            print("[SerialHAL] 串口已关闭")

    def open(self,port_name,baudrate_name,parity_name):
        try:
            if port_name and not self.handler_serial:
                self.handler_serial=serial.Serial(port=port_name,baudrate=baudrate_name, parity=parity_name, timeout=0.1)
            else:
                print("串口已经打开")
                return None
        except serial.SerialException as e:
            print(f"连接失败: {e}")
            return None
        else:
            return self.handler_serial


    def write(self, data):
        with self._lock:
            try:
                if self.handler_serial:
                    self.handler_serial.write(f"{data}\r\n".encode())
                    print(f"{data}\r\n".encode())
                    # self.handler_serial.write(data)
                    print(f"已发送数据：{data}")
                else:
                    print("串口未打开")
            except Exception as e:
                print(f"{e}")

    def read(self):
        with self._lock:
            try:
                rev=self.handler_serial.readline().decode('utf-8').strip()
                print(f"[SerialHAL] 接收: {rev}")
                return rev
            except Exception as e:
                print(f"{e}")
            # try:
            #     bytes_available = self.handler_serial.in_waiting
            #     if bytes_available:
            #         rcv_data = self.handler_serial.read(bytes_available)
            #         rcv_data = rcv_data.decode("utf-8", errors="ignore")
            #         print(f"[SerialHAL] 接收: {rcv_data}")
            #         return rcv_data
            #     else:
            #         return False
            # except Exception as e:
            #     print(f"[SerialHAL] 接收异常: {e}")
            #     return False

    def poll_temp(self):
        with self._lock:
            if self.handler_serial:
                try:
                    self.handler_serial.write(b'i2cDrv temp\r\n')
                    print("i2cDrv temp\r\n")

                    # # 1、开发板首先把 PC发过去的命令，原样回发回来
                    # rcv1 = self.handler_serial.readline()
                    # # 2、开发板发送传感器数据
                    # rcv2 = self.handler_serial.readline()
                    # # 3、开发板最后发送命令提示符
                    # rcv3 = self.handler_serial.readline()

                    # print(rcv1)
                    # print(rcv2)
                    # print(rcv3)
                    # temprature, humidity = self.parse_temp_humi(rcv2)
                    #
                    # print(temprature, humidity)
                    # return temprature, humidity

                except Exception as e:
                    print(f"{e}")
                    # return None,None

    def poll_press(self):
        with self._lock:
            if self.handler_serial:
                try:
                    self.handler_serial.write(b'i2cDrv press\r\n')
                    print("i2cDrv press\r\n")
                    # # 1、开发板首先把 PC发过去的命令，原样回发回来
                    # rcv1 = self.handler_serial.readline()
                    # # 2、开发板发送传感器数据
                    # rcv2 = self.handler_serial.readline()
                    # # 3、开发板最后发送命令提示符
                    # rcv3 = self.handler_serial.readline()
                    #
                    # print(rcv1)
                    # print(rcv2)
                    # print(rcv3)
                    # pressure = self.parse_press(rcv2)
                    # return pressure

                except Exception as e:
                    print(f"{e}")
                    # return None

    def poll_acc(self):
        with self._lock:
            if self.handler_serial:
                try:
                    self.handler_serial.write(b'i2cDrv acc\r\n')
                    print("i2cDrv acc\r\n")
                    # # 1、开发板首先把 PC发过去的命令，原样回发回来
                    # rcv1 = self.handler_serial.readline()
                    # # 2、开发板发送传感器数据
                    # rcv2 = self.handler_serial.readline()
                    # # 3、开发板最后发送命令提示符
                    # rcv3 = self.handler_serial.readline()
                    #
                    # print(rcv1)
                    # print(rcv2)
                    # print(rcv3)
                    # x, y, z = self.parse_acc(rcv2)
                    #
                    # return x,y,z

                except Exception as e:
                    print(f"{e}")
                    # return None,None,None

    def poll_light(self):
        with self._lock:
            if self.handler_serial:
                try:
                    self.handler_serial.write(b'i2cDrv light\r\n')
                    print("i2cDrv light\r\n")
                    # # 1、开发板首先把 PC发过去的命令，原样回发回来
                    # rcv1 = self.handler_serial.readline()
                    # # 2、开发板发送传感器数据
                    # rcv2 = self.handler_serial.readline()
                    # # 3、开发板最后发送命令提示符
                    # rcv3 = self.handler_serial.readline()
                    #
                    # print(rcv1)
                    # print(rcv2)
                    # print(rcv3)
                    # light = self.parse_light(rcv1)
                    # return light

                except Exception as e:
                    print(f"{e}")
                    # return None
    def parse_temp_humi(self, data):
        # print("发送成功")
        target_content = data.decode('utf-8')
        # print("target_content", target_content)
        string_list = target_content.split(' ')
        # print("string_list", string_list)
        temprature = string_list[2]
        humidity = string_list[-1]
        return temprature, humidity

    def parse_press(self, data):
        # print("发送成功")
        target_content = data.decode('utf-8')
        # print("target_content", target_content)
        string_list = target_content.split(' ')
        # print("string_list", string_list)
        press = string_list[2]

        return press
    def parse_light(self, data):
        # print("发送成功")
        target_content = data.decode('utf-8')

        print("target_content", target_content)
        string_list = target_content.split(' ')

        print("string_list", string_list)
        light = string_list[2]
        return light
    def parse_acc(self, data):
        # print("发送成功")
        target_content = data.decode('utf-8')
        # print("target_content", target_content)
        string_list = target_content.split(' ')
        # print("string_list", string_list)
        x = string_list[2]
        y = string_list[5]
        z = string_list[-1]
        return x, y,z
