from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot
from PyQt5.QtWidgets import QWidget

from utils.global_state import GlobalState
from utils.config_manager import ConfigManager


class SignalsCoreController(QObject):
    aa = pyqtSignal(str, str)
    bb = pyqtSignal(str)
    # para1: print content
    # para2: color: black, red, blue
    print_sys_mon_console = pyqtSignal(str, str)

class CoreController(QObject):
    def __init__(self, threadpool):
        super(CoreController, self).__init__()
        self.thread_pool = threadpool

        self.__init_instance_var()

        self.__restore_settings()

        self.__init_page_state()

        self.__connect()

    # 初始化实例变量（成员变量）
    def __init_instance_var(self):
        self.__global_state = GlobalState()
        self.signals = SignalsCoreController()
        self.__hal = HardwareManager()


    # 加载文件中的用户设置
    def __restore_settings(self):
        self.__config_man = ConfigManager()
        self.__config_data = self.__config_man.get_section("controller_core")


    def __connect(self):
        pass


    def __init_page_state(self):
        # 获取当前模型
        if self.__global_state.coupling_inspect.curr_infer_model != "":
            model_item = self.__global_state.coupling_inspect.curr_infer_model
        else:
            self.signals.print_sys_mon_console.emit("获取当前推理模型失败", "red")

    # main.py中的线程控制器
    def thread_controller(self, thread, memo):
        if thread == "t_daq":
            if not self.__global_state.hd_state.daq_is_working:
                if self.__hal.init_and_open_daq():
                    self.thread_pool.start(self.t_daq)
                else:
                    self.signals.print_sys_mon_console.emit("采集卡初始化、启动失败", "red")
            else:
                self.signals.print_sys_mon_console.emit("采集卡已经启动", "blue")

        # # 检查 obj 是否有可调用的 my_method 方法
        # if hasattr(thread, 'name') and callable(getattr(thread, 'name')):
        #     print("对象有可调用的 my_method 方法.")
        #     print("thread_start: ", thread.name())
        # else:
        #     print("对象没有可调用的 my_method 方法.")


    @pyqtSlot(str)
    def __on_sig_start_thread_motor_move(self, value):
        # print("__on_sig_start_thread_motor_move")
        if value == "start_t_manual_run":
            self.t_motor_manual_run = ThreadMotorManualRun(self.dialog_coll_samples.pos_abs_destination,
                                                           self.dialog_coll_samples.manual_para,
                                                           self.dialog_coll_samples.SynMModelPara
                                                           )
            self.t_motor_manual_run.signals.thread_terminate.connect(self.dialog_coll_samples.on_sig_thread_terminate)
            # self.threadpool.start(self.t_motor_manual_run)

        # 开始 复杂负样本
        elif value == "collecting_complex_neg_sample":
            # 断开
            try:
                self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_n.run)
                # print("Disconnected handle_signal_1")
            except TypeError:
                print("t_daq self.infer.run was not connected")

            # 手动启动样本保存
            self.t_daq.on_sig_save_sample_data_start_stop(1)

        # 停止 复杂负样本
        elif value == "stop_collecting_complex_neg_sample":
            # 手动通知daq线程，停止样本保存
            self.t_daq.on_sig_save_sample_data_start_stop(-1)
            # 手动通知coll sample模块，保存复杂样本数据
            self.dialog_coll_samples.on_sig_thread_terminate("complex_end")

        elif value == "start_t_collecting_sample":
            # if self.t_daq is not None:
            #     self.t_daq.kill()
            #     time.sleep(0.5)

            # self.t_daq = ThreadDaqAccess(self.daq_instance, self.hal_plc_distance)

            self.t_motor_collecting_sample = ThreadMotorCollSamples(self.dialog_coll_samples.sync_mode_move_para,
                                                                    self.dialog_coll_samples.async_mode_move_para,
                                                                    self.dialog_coll_samples.LPModel,
                                                                    self.dialog_coll_samples.ZinitPos,
                                                                    self.dialog_coll_samples.runOAlongLen,
                                                                    self.dialog_coll_samples.runTAlongLen,
                                                                    )

            # 相互连接信号

            # 断开
            try:
                self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_n.run)
                # print("Disconnected handle_signal_1")
            except TypeError:
                print("t_daq self.infer.run was not connected")

            # 电机线程通知采集卡线程，开始/停止保存数据
            self.t_motor_collecting_sample.signals.save_sample_data_start_stop.connect(
                self.t_daq.on_sig_save_sample_data_start_stop)

            # 采集卡线程通知电机线程，发采集的数据
            # self.t_daq.signals.save_sample_data_finish.connect(self.t_motor_collecting_sample.on_sig_save_sample_data_finish)

            # 因为要绘制样本图形，采集卡收到电机线程发来的停止保存数据信号后，首先把数据发给sys setting模块的on_sig_plot_sample_raw打印，并过滤处理
            self.t_daq.signals.save_sample_data_finish.connect(self.on_sig_plot_sample_raw)

            # on_sig_plot_sample_raw过滤处理数据后，把最终样本19*6，发给collecting samples中保存
            self.sig_sys_settings.save_sample_filter.connect(self.dialog_coll_samples.on_sig_save_sample_data_filter)

            self.t_motor_collecting_sample.signals.thread_terminate.connect(
                self.dialog_coll_samples.on_sig_thread_terminate)
            self.t_motor_collecting_sample.signals.save_pos_update_label.connect(
                self.dialog_coll_samples.on_sig_save_pos_update_label)

            # 启动线程
            # self.threadpool.start(self.t_daq)
            # self.threadpool.start(self.t_motor_collecting_sample)

        elif value == "stop_t_collecting_sample":
            # self.t_motor_collecting_sample.signals.save_sample_data_start_stop.disconnect(
            #     self.t_daq.on_sig_save_sample_data_start_stop)
            # self.t_daq.signals.save_sample_data_finish.disconnect(
            #     self.t_motor_collecting_sample.on_sig_save_sample_data_finish)
            # 停止线程
            self.t_motor_collecting_sample.kill()

    # @asyncSlot()
    def on_cb_model_select(self):
        selected_text = self.page_settings_gen.ui.cb_model_select.currentText()

        # 保存到json配置文件
        self.__config_man.set_value('cp_detect', 'model_name', selected_text)

        globalData.time_back_tracking_delay_chn_nor = 1

        # 如果当前daq、infer已启动且已连接
        # 首先断开、然后加载模型、重连
        if self.t_daq is not None:
            # if self.infer_n is not None and globalData.f_infer_nor_is_connect:
            if self.__global_state.coupling_inspect.chn_nor_enable:
                # 断开
                self.__global_state.coupling_inspect.chn_nor_enable = False
                time.sleep(0.5)
                # try:
                #     self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_n.run)
                # except TypeError:
                #     print("t_daq self.infer_n.run was not connected")
                # else:
                #     globalData.f_infer_nor_is_connect = False

                # 加载模型
                self.infer_n.load_model(selected_text)

                # 重连
                self.__global_state.coupling_inspect.chn_nor_enable = True
                # self.t_daq.signals.daq_to_infer_data_frame.connect(self.infer_n.run)
                # globalData.f_infer_nor_is_connect = True

            # if self.infer_l is not None and globalData.f_infer_low_is_connect:
            if self.__global_state.coupling_inspect.chn_low_enable:
                # 断开
                self.__global_state.coupling_inspect.chn_low_enable = False
                time.sleep(0.5)
                # try:
                #     self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_l.run)
                # except TypeError:
                #     print("t_daq self.infer_l.run was not connected")
                # else:
                #     globalData.f_infer_low_is_connect = False

                # 加载模型
                self.infer_l.load_model(selected_text)

                # 重连
                self.__global_state.coupling_inspect.chn_low_enable = True
                # self.t_daq.signals.daq_to_infer_data_frame.connect(self.infer_l.run)
                # globalData.f_infer_low_is_connect = True

        current_time = QTime.currentTime()
        time_string = current_time.toString('hh:mm:ss')
        self.page_settings_gen.ui.lb_model_change.setText(f"{time_string}, 已加载模型：{selected_text}")

    @pyqtSlot()
    def on_pb_infer_control(self):
        # print("on_pb_infer_control")
        sender = self.sender()
        if sender == self.pb_infer_control_chn_nor:
            # print("sender == self.pb_infer_control_chn_nor")
            if self.pb_infer_control_chn_nor.isChecked():
                if self.t_daq is not None and self.infer_n is not None:
                    # daq采集到的fram数据，同时发送给两种模式推理，
                    # 注意不能重复连接，否则会调用两次槽函数
                    if not globalData.f_infer_nor_is_connect:
                        self.t_daq.signals.daq_to_infer_data_frame.connect(self.infer_n.run)
                        globalData.f_infer_nor_is_connect = True

                    self.lb_infer_status_chn_n.setText("已打开")
                else:
                    print("通道N，daq连接失败")

            # 断开infer
            else:
                if self.t_daq is not None and self.infer_n is not None:
                    if globalData.f_infer_nor_is_connect:
                        # 断开
                        try:
                            self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_n.run)
                        except TypeError:
                            print("t_daq self.infer.run was not connected")
                        else:
                            globalData.f_infer_nor_is_connect = False
                        self.lb_infer_status_chn_n.setText("已关闭")
                else:
                    print("通道N，daq连接失败")
        elif sender == self.pb_infer_control_chn_low:
            # 按下按钮后，如果它被切换到选中状态，isChecked()返回True。
            if self.pb_infer_control_chn_low.isChecked():
                if self.t_daq is not None and self.infer_l is not None:
                    # daq采集到的fram数据，同时发送给两种模式推理，
                    # 注意不能重复连接，否则会调用两次槽函数
                    if not globalData.f_infer_low_is_connect:
                        self.t_daq.signals.daq_to_infer_data_frame.connect(self.infer_l.run)
                        globalData.f_infer_low_is_connect = True

                    self.lb_infer_status_chn_l.setText("已打开")
                else:
                    self.lb_infer_status_chn_l.setText("打开失败，daq或infer_l未初始化")
                    print("通道L打开失败，daq或infer_l未初始化")

            # 断开infer
            else:
                if self.t_daq is not None and self.pb_infer_control_chn_low is not None:
                    if globalData.f_infer_low_is_connect:
                        # 断开
                        try:
                            self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_l.run)
                        except TypeError:
                            print("t_daq self.infer.run was not connected")
                        else:
                            globalData.f_infer_low_is_connect = False
                        self.lb_infer_status_chn_l.setText("已关闭")
                else:
                    self.lb_infer_status_chn_l.setText("关闭失败，daq或infer_l未初始化")
                    print("通道L，daq连接失败")

    def on_sig_disconnect_infer(self):
        if self.t_daq is not None:
            # 断开
            try:
                self.t_daq.signals.daq_to_infer_data_frame.disconnect(self.infer_n.run)
            except TypeError:
                print("t_daq self.infer.run was not connected")

