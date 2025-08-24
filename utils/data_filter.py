# -*- coding: utf-8 -*-
"""
@Time ： 2024/12/16 11:09
@Auth ： 周瑞东 Ryan.Zhou
@File ：data_filter.py
"""
import numpy as np


class MovingAverage:
    def __init__(self, window_size):
        """初始化滑动平均滤波器"""
        self.window_size = window_size
        self.data = np.zeros(window_size)  # 用于存储数据的缓冲区
        self.index = 0  # 当前插入位置
        self.count = 0  # 计数已添加的数据点

    def add_data_point(self, new_value):
        """添加新的数据点并返回当前的滑动平均值"""
        # 更新缓冲区
        self.data[self.index] = new_value
        self.index = (self.index + 1) % self.window_size  # 循环更新索引
        self.count = min(self.count + 1, self.window_size)  # 计数只到窗口大小

        # 计算当前滑动平均
        return np.sum(self.data) / self.count