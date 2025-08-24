# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/25 11:11
@Auth ： 周瑞东 Ryan.Zhou
@File ：sub_t_monitoring_conn.py
"""
import time
import random
from paho.mqtt import client as mqtt_client
from PyQt5.QtCore import QObject, pyqtSignal, QRunnable, QThread, pyqtSlot
from utils.global_state import GlobalState
from hal.hardware_manager import HardwareManager


class ThreadMqttConn(QObject):

    sensor_data_json = pyqtSignal(str)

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

    @pyqtSlot()
    def run(self):
        self.is_running = True
        print("running......................")
        while self.is_running:

            while self.is_paused:#线程挂起
                time.sleep(0)

            client = self.connect_mqtt()
            self.subscribe(client)
            client.loop_forever()

            # QThread.msleep(1000)  # 使用 QThread.msleep 延时 1 秒

        self.finished.emit()
        pass
    def connect_mqtt(self) -> mqtt_client:
        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                print("Connected to MQTT Broker!")
            else:
                print("Failed to connect, return code %d\n", rc)

        client = mqtt_client.Client(self.client_id)
        # client.username_pw_set(username, password)
        client.on_connect = on_connect
        client.connect(self.broker, self.port)
        return client


    def subscribe(self,client: mqtt_client):
        def on_message(client, userdata, msg):
            # if not msg or not msg.payload:
            self.data=msg.payload.decode()
            print(f"Received `{self.data}` from `{msg.topic}` topic")

            self.sensor_data_json.emit(self.data)
            pass
            # data = json.loads(msg.payload.decode())
            # print(data["autoc"])
            # print(data["led"])
            # print(data["fan"])

        client.subscribe(self.topic)
        client.on_message = on_message
