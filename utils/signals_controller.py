# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/26 10:19
@Auth ： 周瑞东 Ryan.Zhou
@File ：signals_controller.py
"""

from typing import Dict, Union

from pages.page_home import PageHome
from pages.page_database import PageDatabase
from controllers.controller_core import ControllerCore


# 使用 Union 来定义 XI与Y的联合类型
PageType = Union[PageHome,PageDatabase]

ControllerType = Union[ControllerCore]


class SignalsController:
    def __init__(self,
                 pages:  Dict[str, PageType],
                 controllers: Dict[str, ControllerType]):
        self.pages = pages
        self.controllers = controllers

    def connect_signals(self):
        self.controllers["ctrl_core"].t_monitor_conn.update_navi_time.connect(self.controllers["ctrl_core"].on_sig_update_time)#每隔一秒接收一次信号

        self.controllers["ctrl_core"].t_mqtt_conn.sensor_data_json.connect(self.pages["page_data"].collect_data)

        self.pages["page_data"].signals.start_model.connect(self.controllers["ctrl_core"].start_model_thread)
        self.pages["page_data"].signals.start_anasys.connect(self.controllers["ctrl_core"].start_anasys_thread)
        self.pages["page_data"].signals.stop_anasys.connect(self.controllers["ctrl_core"].stop_anasys_thread)
        self.pages["page_data"].signals.pause_anasys.connect(self.controllers["ctrl_core"].pause_anasys_thread)

        self.pages["page_data"].signals.reconnect.connect(self.controllers["ctrl_core"].reconnectMqtt)

        self.controllers["ctrl_core"].t_model_conn.pre_result_feather.connect(self.pages["page_data"].show_results)



