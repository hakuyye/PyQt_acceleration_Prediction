# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/25 11:11
@Auth ： 周瑞东 Ryan.Zhou
@File ：sub_t_monitoring_conn.py
"""
import time

import numpy as np
import pandas as pd
from PyQt5.QtCore import QObject, pyqtSignal, QRunnable, QThread, pyqtSlot
from utils.global_state import GlobalState
from hal.hardware_manager import HardwareManager


class ThreadModelConn(QObject):

    pre_result_feather=pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self):
        super(ThreadModelConn, self).__init__()
        self.__gs = GlobalState()
        self.is_paused = True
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

            if self.__gs.model.start_predict:
                result_pre=self.predict_new_data(self.__gs.mqtt.data_cache_300)
                self.pre_result_feather.emit(result_pre)
            time.sleep(5)

        self.finished.emit()

    def predict_new_data(self, new_data):
        """
        使用训练好的模型预测新数据

        参数:
        model_path: 模型文件路径(.pkl)
        new_data: 新数据DataFrame，需要包含x_acc, y_acc, z_acc, created_at列

        返回:
        预测结果和概率
        """
        # 复制数据以避免修改原始数据
        data = new_data.copy()# ===================================子线程---采集数据，实时分析

        # 预处理新数据（与训练时相同的步骤）
        # 处理时间戳
        data['created_at'] = pd.to_numeric(data['created_at'].str.replace("'", ""), errors='coerce')

        # 创建时间特征
        data['datetime'] = pd.to_datetime(data['created_at'], unit='ms')
        data['hour'] = data['datetime'].dt.hour
        data['minute'] = data['datetime'].dt.minute
        data['second'] = data['datetime'].dt.second

        # 计算时间差（以秒为单位）
        data['time_diff'] = data['created_at'].diff().fillna(0) / 1000  # 转换为秒

        # 计算加速度的统计特征
        data['acc_magnitude'] = np.sqrt(data['x_acc'] ** 2 + data['y_acc'] ** 2 + data['z_acc'] ** 2)

        # 创建滚动窗口特征
        window_size = 5
        for col in ['x_acc', 'y_acc', 'z_acc', 'acc_magnitude']:
            data[f'{col}_mean'] = data[col].rolling(window=window_size).mean()
            data[f'{col}_std'] = data[col].rolling(window=window_size).std()
            data[f'{col}_max'] = data[col].rolling(window=window_size).max()
            data[f'{col}_min'] = data[col].rolling(window=window_size).min()

        # 填充滚动窗口产生的NaN值
        data = data.fillna(method='bfill')

        # 确保所有必要的特征列都存在
        missing_cols = set(self.__gs.model.feature_columns) - set(data.columns)
        for col in missing_cols:
            data[col] = 0  # 添加缺失的特征列并填充默认值

        # 选择正确的特征列
        X_new = data[self.__gs.model.feature_columns]

        # 标准化
        X_new_scaled = self.__gs.model.scaler.transform(X_new)

        # 预测
        predictions_encoded = self.__gs.model.model.predict(X_new_scaled)
        predictions = self.__gs.model.label_encoder.inverse_transform(predictions_encoded)

        # 预测概率
        probabilities = self.__gs.model.model.predict_proba(X_new_scaled)

        # 创建包含预测结果的DataFrame
        result_df = data.copy()
        result_df['predicted_label'] = predictions

        # 添加每个类别的概率
        for i, class_name in enumerate(self.__gs.model.label_encoder.classes_):
            result_df[f'prob_{class_name}'] = probabilities[:, i]

        return result_df