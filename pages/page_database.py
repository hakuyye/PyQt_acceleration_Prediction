# -*- coding: utf-8 -*-
"""
@Time ： 2024/12/11 16:19
@Auth ： 周瑞东 Ryan.Zhou
@File ：page_inspect.py
"""
from collections import deque
from itertools import islice
import json

import joblib
from PyQt5.QtChart import QChart, QLineSeries, QValueAxis, QChartView
from PyQt5.QtGui import QColor, QPainter
from PyQt5.QtSql import QSqlDatabase, QSqlQuery, QSqlTableModel
from fontTools.pens.basePen import NullPen
import time
from PyQt5 import QtCore
from PyQt5.QtCore import QObject, pyqtSignal, QThread, Qt, pyqtSlot, QTimer, QRunnable, pyqtSignal, QThreadPool
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGraphicsRectItem, QFileDialog, QMessageBox, QGridLayout, QGroupBox, \
    QLabel, QHeaderView, QCheckBox

from test import extract_features
from ui.page_database import Ui_Form
from utils.global_state import GlobalState
import serial.tools.list_ports
from hal.hardware_manager import HardwareManager
import pyqtgraph as pg
import numpy as np
from html import escape
import pandas as pd



#跨模块信号
class SignalsDatabase(QObject):
    # test = pyqtSignal(str)
    # open_serial = pyqtSignal()
    open_rec = pyqtSignal()
    # close_serial = pyqtSignal()
    close_rec = pyqtSignal()
    pass


#调用UI
class PageDataBaseUI(QWidget, Ui_Form):
    def __init__(self):
        # 使用 uic 动态加载 .ui 文件
        super().__init__()
        self.setupUi(self)


class PageDatabase(QWidget):

    def __init__(self):
        super(PageDatabase, self).__init__()

        self.__init_instance_var()
        #恢复保存用户设置参数
        self.__restore_settings()
        # self.init_page_state()

        self.thread=None
        # 创建模型(不立即加载数据)
        # self.db=None
        # self.model=None

        # 传感器配置
        self.sensors = {
            # '温度传感器': {'unit': '°C', 'min': 20, 'max': 40},
            # '湿度传感器': {'unit': '%', 'min': 30, 'max': 80},
            # '光照传感器': {'unit': 'lux', 'min': 0, 'max': 1500},
            # '气压传感器': {'unit': 'hPa', 'min': 980, 'max': 1020},
            'x轴加速度': {'unit': 'm/s²', 'min': -15, 'max': 15},
            'y轴加速度': {'unit': 'm/s²', 'min': -15, 'max': 15},
            'z轴加速度': {'unit': 'm/s²', 'min': -15, 'max': 15},
            # '采样率': {'unit': '%', 'min': 0, 'max': 100}
        }
        # 分页参数
        self.data_buffer = {name: deque(maxlen=50) for name in self.sensors}
        self.time_buffer=deque(maxlen=50)
        self.count = 0
        self.curr_label=self.ui.comboBox_7.currentText()
        self.query = None
        self.current_page = 1
        self.rows_per_page = 9  # 每页显示行数
        self.init_database()
        self.init_ui()
        self.load_page(1)
        self.__connect()
        self.last_index = -1
        self.open_mqtt_signal=0


    def init_page_state(self):
        self.is_open=0#关闭状态

        pass

    def __init_instance_var(self):
        self.__gs = GlobalState()
        self.ui = PageDataBaseUI()
        self.signals = SignalsDatabase()
        self.__hal=HardwareManager()#'__hal'两个下划线，表示私有化实例变量，只有在本类中才能使用

    def __restore_settings(self):
        pass

    def __connect(self):

        self.ui.pushButton_first.clicked.connect(lambda: self.load_page(1))#首页
        self.ui.pushButton_up.clicked.connect(self.prev_page)#上一页
        self.ui.pushButton_down.clicked.connect(self.next_page)#下一页
        self.ui.pushButton_last.clicked.connect(self.last_page)#尾页
        self.ui.spinBox_page.valueChanged.connect(self.jump_to_page)
        self.ui.spinBox_row.valueChanged.connect(self.change_rows_per_page)
        self.ui.pushButton_start_2.clicked.connect(self.open_serial)
        self.ui.pushButton_stop_2.clicked.connect(self.close_serial)
        self.ui.pushButton_out_2.clicked.connect(self.export_data)
        self.ui.comboBox_7.currentIndexChanged.connect(self.onSelectionChanged)
        pass

    def init_database(self):
        # 创建SQLite数据库连接
        self.db = QSqlDatabase.addDatabase('QSQLITE')
        self.db.setDatabaseName('database/db.db')  # 文件数据库

        if not self.db.open():
            QMessageBox.critical(self, '错误', '无法打开数据库')
            return False

        # 创建示例表并插入测试数据(如果表不存在)
        self.query = QSqlQuery()
        self.query.exec_("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                temperature REAL,
                humidity REAL,
                illumination REAL,
                pressure REAL,
                x_acc REAL,
                y_acc REAL,
                z_acc REAL,
                created_at INTEGER DEFAULT (strftime('%s', 'now') * 1000 + CAST(substr(strftime('%f', 'now'), 4) AS INTEGER))
            )
        """)
        # # 创建索引提高查询性能
        # # query.exec_("CREATE INDEX IF NOT EXISTS idx_timestamp ON sensor_readings(timestamp)")
        # # query.exec_("CREATE INDEX IF NOT EXISTS idx_sensor_name ON sensor_readings(sensor_name)")

        # 检查表中是否有数据，没有则插入测试数据
        self.query.exec_("SELECT COUNT(*) FROM products")
        return True

    def init_ui(self):
        # # 添加一个复选框控制是否显示弹窗
        # self.enablePopupCheck = QCheckBox("启用选择弹窗", self)
        # self.enablePopupCheck.setChecked(True)
        # self.ui.verticalLayout_8.addWidget(self.enablePopupCheck)

        self.ui.spinBox_row.setValue(self.rows_per_page)
        self.ui.spinBox_page.setValue(self.rows_per_page)
        right_layout = QVBoxLayout()
        # 创建图表
        self.chart = QChart()
        self.chart.setTitle("传感器数据趋势")
        self.chart.legend().setVisible(True)
        self.chart.legend().setAlignment(Qt.AlignBottom)

        # 创建系列
        self.series = {}
        colors = ['#FF0000', '#00FF00', '#0000FF', '#FF00FF', '#00FFFF']
        for i, (name, config) in enumerate(self.sensors.items()):
            series = QLineSeries()
            series.setName(f"{name} ({config['unit']})")
            colors = [QColor("red"), QColor("blue"), QColor("green")]  # 使用 QColor 包装字符串
            series.setColor(colors[i % len(colors)])  # 现在参数类型正确
            self.series[name] = series
            self.chart.addSeries(series)

        # 设置坐标轴
        self.axisX = QValueAxis()
        self.axisX.setTitleText("时间")
        self.axisX.setLabelFormat("%H:%M:%S")
        self.chart.addAxis(self.axisX, Qt.AlignBottom)

        self.axisY = QValueAxis()
        self.axisY.setTitleText("值")
        self.chart.addAxis(self.axisY, Qt.AlignLeft)

        for series in self.series.values():
            series.attachAxis(self.axisX)
            series.attachAxis(self.axisY)

        # 图表视图
        self.chart_view = QChartView(self.chart)
        self.chart_view.setRenderHint(QPainter.Antialiasing)
        right_layout.addWidget(self.chart_view)
        self.ui.frame_15.setLayout(right_layout)

        self.model = QSqlTableModel(db=self.db)
        self.model.setTable('products')
        self.model.setEditStrategy(QSqlTableModel.OnManualSubmit)

        # 设置表头
        self.model.setHeaderData(0, Qt.Horizontal, 'ID')
        self.model.setHeaderData(1, Qt.Horizontal, '标签')
        self.model.setHeaderData(2, Qt.Horizontal, '温度')
        self.model.setHeaderData(3, Qt.Horizontal, '湿度')
        self.model.setHeaderData(4, Qt.Horizontal, '光照')
        self.model.setHeaderData(5, Qt.Horizontal, '气压')
        self.model.setHeaderData(6, Qt.Horizontal, 'X加速度')
        self.model.setHeaderData(7, Qt.Horizontal, 'Y加速度')
        self.model.setHeaderData(8, Qt.Horizontal, 'Z加速度')
        self.model.setHeaderData(9, Qt.Horizontal, '创建时间')
        self.ui.tableView_2.setColumnWidth(0, 1000)  # 均匀拉伸所有列
        self.ui.tableView_2.setColumnWidth(1, 1000)  # 均匀拉伸所有列
        self.ui.tableView_2.setColumnWidth(2, 1000)  # 均匀拉伸所有列
        pass

    def calculate_total_pages(self):
        """计算总页数"""
        self.query = QSqlQuery("SELECT COUNT(*) FROM products")
        if self.query.next():
            total_rows = self.query.value(0)
            return (total_rows + self.rows_per_page - 1) // self.rows_per_page
        return 1
    def load_page(self, page):
        """加载指定页的数据"""
        total_pages = self.calculate_total_pages()
        # 确保页码在有效范围内
        if page < 1:
            page = 1
        elif page > total_pages:
            page = total_pages

        self.current_page = page

        # 计算LIMIT和OFFSET
        offset = (page - 1) * self.rows_per_page

        # 使用SQL查询实现分页
        self.query_str = f"""
            SELECT * FROM products
            ORDER BY id
            LIMIT {self.rows_per_page} OFFSET {offset}
        """

        self.model.setQuery(QSqlQuery(self.query_str))

        # 绑定模型到视图
        self.ui.tableView_2.setModel(self.model)
        self.ui.tableView_2.resizeColumnsToContents()

        # 更新分页控件状态
        self.update_pagination_controls(total_pages)
    def update_pagination_controls(self, total_pages):
        """更新分页控制组件的状态"""
        # 更新页码信息标签
        self.ui.label_page_2.setText(f'第 {self.current_page} 页 / 共 {total_pages} 页')

        # 更新页码选择框范围
        self.ui.spinBox_page.setMaximum(total_pages)
        self.ui.spinBox_page.setValue(self.current_page)

        # 更新按钮状态
        self.ui.pushButton_first.setEnabled(self.current_page > 1)
        self.ui.pushButton_up.setEnabled(self.current_page > 1)
        self.ui.pushButton_down.setEnabled(self.current_page < total_pages)
        self.ui.pushButton_last.setEnabled(self.current_page < total_pages)
    def prev_page(self):
        """加载上一页"""
        self.load_page(self.current_page - 1)
    def next_page(self):
        """加载下一页"""
        self.load_page(self.current_page + 1)
    def jump_to_page(self, page):
        """跳转到指定页"""
        if page != self.current_page:
            self.load_page(page)
    def last_page(self):
        """加载最后一页"""
        total_pages = self.calculate_total_pages()
        self.load_page(total_pages)
    def change_rows_per_page(self, rows):
        """更改每页显示的行数"""
        self.rows_per_page = rows
        self.load_page(1)  # 重置到第一页

    def closeEvent(self):
        self.db.close()
        # event.accept()

    def open_serial(self):
        self.ui.label_12.setText("数据采集中 . . . ")
        self.open_mqtt_signal=1
        # self.last_time = time.perf_counter()
        # self.serial_port=self.__hal.serial.open("COM3",115200,'N')
        # if self.serial_port!=None:
        #     print("串口打开成功database")
        #     # self.signals.open_serial.emit()
        #     self.signals.open_rec.emit()
        #     self.timer.start(500)#开启定时器
        # 并且显示在图标，和数据库中
        # 保存数据到数据库
        pass

    def close_serial(self):
        self.ui.label_12.setText(" ")
        self.open_mqtt_signal = 0
        # self.signals.stop_serial.emit()
        # self.signals.stop_rec.emit()
        # self.__hal.serial.close()
#将接收数据列表清空

        pass

    def export_data(self):
        output_file = "products.xlsx"
        if not self.db.open():
            print("无法连接数据库！")
            return False
            # 使用 QSqlTableModel 获取数据

        self.model.select()

        # 将数据提取到列表
        data = []
        for row in range(self.model.rowCount()):
            row_data = []
            for column in range(self.model.columnCount()):
                item = self.model.data(self.model.index(row, column))
                if isinstance(item, (int, float)) and len(str(item)) > 10:
                    # 对于长数字，存储为字符串前缀（Excel会识别为文本）
                    item = f"{str(item)}"
                row_data.append(item)
            data.append(row_data)

        # 获取列名
        column_names = [self.model.headerData(i, 1) for i in range(self.model.columnCount())]

        # 转换为 pandas DataFrame 并导出 Excel
        df = pd.DataFrame(data, columns=column_names)
        df.to_excel(output_file, index=False)

        self.db.close()
        return True
        pass

    def collect_data(self,mqtt_data):
        # self.array
        # acc_data=list()
        rate = self.tample_rate()
        if rate != None:
            self.ui.label_18.setText(str(rate))  # 采样率

        data = json.loads(mqtt_data)
        for row, (name, config) in enumerate(self.sensors.items()):
            if name=='x轴加速度':
                value=float(data["acc"]["acc[x]"])
                # acc_data.append(value)
            elif name=='y轴加速度':
                value = float(data["acc"]["acc[y]"])
                # acc_data.append(value)
            elif name == 'z轴加速度':
                value = float(data["acc"]["acc[z]"])
                # acc_data.append(value)

            self.data_buffer[name].append(value)
        # 更新图表数据
            self.series[name].clear()
            for i, (t, v) in enumerate(zip(self.time_buffer, self.data_buffer[name])):
                self.series[name].append(t, v)
            # 调整坐标轴范围
            if self.time_buffer:
                self.axisX.setRange(min(self.time_buffer), max(self.time_buffer))

            # 调整Y轴范围
            all_values = [v for buffer in self.data_buffer.values() for v in buffer]
            if all_values:
                margin = (max(all_values) - min(all_values)) * 0.1
            self.axisY.setRange(min(all_values) - margin, max(all_values) + margin)

        self.ui.label.setText(data["tem"]) # 温度
        self.ui.label_3.setText(data["hum"]) # 湿度
        self.ui.label_8.setText(data["pressure"])  # 气压
        print(f"light = {data["light"]}")
        self.ui.label_5.setText(data["light"])  # 光照
        self.ui.label_13.setText(data["acc"]["acc[x]"])  # x
        self.ui.label_16.setText(data["acc"]["acc[y]"])  # y
        self.ui.label_23.setText(data["acc"]["acc[z]"])  # z


        if self.open_mqtt_signal==1:

            self.save_to_database(data["tem"], data["hum"], data["light"], data["pressure"], data["acc"]["acc[x]"],
                                  data["acc"]["acc[y]"], data["acc"]["acc[z]"])
            self.last_page()
            # self.model.select()
            # print(data["autoc"])
            # print(data["led"])
            # print(data["fan"])
        pass
            # 开始定时器
            #采集数据代码：
        # 并且显示在图标，和数据库中
        # 保存数据到数据库
        pass


    def receive_data(self):#接收数据--》保存到列表中

        pass

    def onSelectionChanged(self, index):

        # if index == self.last_index:
        #     return

        self.last_index = index#记录上一个标签序号
        print(index)
        selected_text = self.ui.comboBox_7.currentText()

        if selected_text == "添加...":
            dialog = QMessageBox(self)
            dialog.setWindowTitle("添加标签")
            dialog.setText("请输入您的标签:")

            # 添加输入框
            dialog.setStandardButtons(QMessageBox.Ok | QMessageBox.Cancel)
            dialog.setDefaultButton(QMessageBox.Ok)

            # 创建输入控件
            input_widget = QWidget()
            input_layout = QVBoxLayout()

            # 添加多个输入字段
            from PyQt5.QtWidgets import QLineEdit, QFormLayout
            form = QFormLayout()

            self.nameEdit = QLineEdit()


            form.addRow("名称:", self.nameEdit)


            input_layout.addLayout(form)
            input_widget.setLayout(input_layout)

            # 将输入控件添加到对话框中
            dialog.layout().addWidget(input_widget, 1, 1)

            # 调整对话框大小
            dialog.resize(400, 200)

            ret = dialog.exec_()

            if ret == QMessageBox.Ok:
                name = self.nameEdit.text().strip()
                self.ui.comboBox_7.insertItem(1,name)
                self.ui.comboBox_7.setCurrentIndex(1)
                print(name)
    def save_to_database(self, tem, hum, light, press,x,y,z):

        self.curr_label = self.ui.comboBox_7.currentText()
        self.query.exec_(f"""
            INSERT INTO products (label, temperature, humidity, illumination, pressure, x_acc, y_acc, z_acc)
            VALUES ('{self.curr_label}',{tem}, {hum}, {light}, {press}, {x}, {y}, {z})
        """)

        '''            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                label TEXT NOT NULL,
                temperature REAL,
                humidity REAL,
                illumination REAL,
                pressure REAL,
                x_acc REAL,
                y_acc REAL,
                z_acc REAL,
                created_at INTEGER DEFAULT (strftime('%s', 'now') * 1000 + CAST(substr(strftime('%f', 'now'), 4) AS INTEGER))'''

    def tample_rate(self):
        self.time_buffer.append(time.perf_counter())
        print(self.count)
        if self.count == 0:
            self.last_time = time.perf_counter()
            # self.time_buffer.append(self.last_time)
        self.count += 1

        if self.count == 5:
            self.cur_time = time.perf_counter()
            rate = round(5 / (self.cur_time - self.last_time), 4)
            print("================================", rate)
            self.count = 0
            return rate
        return None

    def predict_realtime(self,acc_data):
        """
        输入: 实时加速度数据 [[x1, y1, z1], [x2, y2, z2], ...] (长度=window_size)
        输出: 动作标签（字符串）
        """
        acc_data = np.array(acc_data)
        # 加载模型（在应用中）
        loaded_model = joblib.load('rf_model.pkl')
        loaded_scaler = joblib.load('scaler.pkl')
        loaded_encoder = joblib.load('label_encoder.pkl')
        # 提取特征并标准化
        features = np.array([list(extract_features(acc_data).values())])
        features_scaled = loaded_scaler.transform(features)

        # 预测
        pred = loaded_model.predict(features_scaled)
        return loaded_encoder.inverse_transform(pred)[0]

    # 模拟实时数据（假设最新50个点）
    # latest_data = np.array([[1.7, -5.8, 8.8], [1.3, -6.3, 6.7], ...])  # 形状需为 (50, 3)
    # print("预测动作:", predict_realtime(latest_data))