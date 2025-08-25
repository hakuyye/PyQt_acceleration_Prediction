# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/25 11:11
@Auth ： 周瑞东 Ryan.Zhou
@File ：sub_t_monitoring_conn.py
"""
import time
import random

import numpy as np
from paho.mqtt import client as mqtt_client
from PyQt5.QtCore import QObject, pyqtSignal, QRunnable, QThread, pyqtSlot
from utils.global_state import GlobalState
from hal.hardware_manager import HardwareManager


class ThreadMqttConn(QObject):
    log_signal = pyqtSignal(str)
    sensor_data_json = pyqtSignal(str)
    showMessage=pyqtSignal(str)

    finished = pyqtSignal()

    def __init__(self):
        super(ThreadMqttConn, self).__init__()
        self.__gs = GlobalState()
        self.is_paused = False
        self.is_killed = False
        self.is_running = False
        # self.ip_addr_des = ip_addr_des
        # self.ip_addr_src = ip_addr_src
        self.__hal = HardwareManager()
        self.client=None
        self.broker = 'broker.emqx.io'
        self.port = 1883
        self.topic = "topic_stm32_pub_xwy"
        # Generate a Client ID with the subscribe prefix.
        self.client_id = f'subscribe-{random.randint(0, 100)}'

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_running = False
        self.stop_mqtt()

    @pyqtSlot()
    def run(self):
        self.is_running = True
        self.client = self.connect_mqtt()
        if self.client:
            self.client.loop_start()  # 启动网络循环

        while self.is_running:

            while self.is_paused:#线程挂起
                time.sleep(0)

            time.sleep(0.01)  # 保持线程运行

        self.showMessage.emit("MQTT线程已停止")
        self.finished.emit()
        pass

    #
    # def connect_mqtt(self) -> mqtt_client:
    #     def on_connect(client, userdata, flags, rc):
    #         if rc == 0:
    #             print("Connected to MQTT Broker!")
    #         else:
    #             print("Failed to connect, return code %d\n", rc)
    #
    #     client = mqtt_client.Client(self.client_id)
    #     # client.username_pw_set(username, password)
    #     client.on_connect = on_connect
    #     client.connect(self.broker, self.port)
    #     return client

    def connect_mqtt(self):
        """连接MQTT代理"""
        try:
            client = mqtt_client.Client(self.client_id)
            # client.username_pw_set(self.username, self.password)

            # 设置回调函数
            client.on_connect = self.on_connect
            client.on_message = self.on_message
            client.on_disconnect = self.on_disconnect

            client.connect(self.broker, self.port, keepalive=60)
            self.__gs.mqtt.mqtt_connect=True
            return client
        except Exception as e:
            self.showMessage.emit(f"MQTT连接失败: {str(e)}")
            self.__gs.mqtt.mqtt_connect = False
            return None

    # def subscribe(self,client: mqtt_client):
    #     def on_message(client, userdata, msg):
    #         # if not msg or not msg.payload:
    #         self.data=msg.payload.decode()
    #         print(f"Received `{self.data}` from `{msg.topic}` topic")
    #
    #         self.sensor_data_json.emit(self.data)
    #         pass
    #         # data = json.loads(msg.payload.decode())
    #         # print(data["autoc"])
    #         # print(data["led"])
    #         # print(data["fan"])
    #
    #     client.subscribe(self.topic)
    #     client.on_message = on_message

    def stop_mqtt(self):
        """停止MQTT连接"""
        if self.client:
            try:
                # 先取消订阅所有主题（可选）
                self.client.unsubscribe(self.topic)
                # 断开连接
                self.client.disconnect()
                # 停止网络循环
                self.client.loop_stop()

                self.showMessage.emit("MQTT连接已关闭")
                self.__gs.mqtt.mqtt_connect = False
            except Exception as e:
                self.showMessage.emit(f"关闭MQTT连接时出错: {str(e)}")
                self.__gs.mqtt.mqtt_connect = True
            finally:
                self.client = None

    # 回调函数
    def on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            self.showMessage.emit("连接到MQTT代理成功")
            # 订阅主题
            client.subscribe(self.topic)

        else:
            self.showMessage.emit(f"连接失败，返回码: {rc}")

    def on_message(self, client, userdata, msg):
        self.data=msg.payload.decode()
        self.showMessage.emit(f"收到消息: {msg.topic} - {self.data}")
        self.sensor_data_json.emit(self.data)



    def on_disconnect(self, client, userdata, rc):
        if rc != 0:
            self.showMessage.emit("意外断开连接")
            self.__gs.mqtt.mqtt_connect = False