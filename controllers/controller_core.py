from PyQt5.QtCore import QObject, pyqtSignal, pyqtSlot, QDateTime, QThread

from sub_threads.sub_t_monitoring_conn import ThreadMonitoringConn
from sub_threads.sub_t_mqtt_conn import ThreadMqttConn
from sub_threads.sub_t_model_conn import ThreadModelConn

from utils.global_state import GlobalState
from utils.config_manager import ConfigManager
from hal.hardware_manager import HardwareManager

class SignalsControllerCore(QObject):
    aa = pyqtSignal(str, str)
    bb = pyqtSignal(str)
    # para1: print content
    # para2: color: black, red, blue
    print_sys_mon_console = pyqtSignal(str, str)

class ControllerCore(QObject):
    def __init__(self, lb_disp_navi_date):
        super(ControllerCore, self).__init__()
        # self.thread_pool = threadpool
        self.__dict_main_widgets = lb_disp_navi_date

        self.__init_instance_var()

        self.__restore_settings()

        # self.init_ctrl_state()

        self.__connect()

    def init_ctrl_state(self):
        self.thread_start("monitor_conn")#开启线程时间
        self.thread_start("mqtt_conn")



        # 初始化实例变量（成员变量）
    def __init_instance_var(self):
        self.__global_state = GlobalState()
        self.signals = SignalsControllerCore()
        self.__hal = HardwareManager()

        self.dict_thread_pool = {}
        '''
        1、必须在此处定义子线程实例，因为稍后在main.py中会跨模块连接信号
        2、必须在init_ctrl_state中启动子线程
        3、因为在main.py中的执行顺序是：初始化各页面各控制器-->跨模块连接信号-->调用各页面各控制器的init
        
        特殊情况，确实需要重新创建线程实例，而且需要跨模块连接信号的，可以使用中间信号层
        '''
        self.t_monitor_conn = ThreadMonitoringConn()#线程
        self.t_mqtt_conn = ThreadMqttConn()
        self.t_model_conn = ThreadModelConn()

    # 加载文件中的用户设置
    def __restore_settings(self):
        self.__config_man = ConfigManager()
        self.__config_data = self.__config_man.get_section("controller_core")

    def __connect(self):
        pass

    def thread_start(self, name):
        # 如果已在运行，跳过
        if name in self.dict_thread_pool:
            print(f"{name} thread already running.")
            return

        # 创建不同 worker 对象


        if name == "monitor_conn":
            worker = self.t_monitor_conn

        elif name == "mqtt_conn":
            worker = self.t_mqtt_conn

        elif name == "model_conn":
            worker = self.t_model_conn

        else:
            print(f"Unknown thread name: {name}")
            return

        thread = QThread()
        worker.moveToThread(thread)# 将worker对象移动到新线程

        thread.started.connect(worker.run)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        print("create worker.......")
        thread.start()
        self.dict_thread_pool[name] = {"thread": thread, "worker": worker}
        print(f"{name} thread started.")

    def thread_stop(self, name):
        if name not in self.dict_thread_pool:
            print(f"{name} thread not found.")
            return

        worker = self.dict_thread_pool[name]["worker"]
        thread = self.dict_thread_pool[name]["thread"]

        worker.resume()
        worker.stop()  # 自定义的退出逻辑
        thread.quit()

        if not thread.wait(1000):  # 等待1秒
            print(f"强制终止线程 {name}")
            thread.terminate()  # 最后手段（慎用）

        del self.dict_thread_pool[name]

        print(f"{name} thread stopped.")


    def on_sig_update_time(self):
        # 获取当前日期和时间
        current_date_time = QDateTime.currentDateTime()

        # 格式化日期和时间为字符串
        date_str = current_date_time.toString("yyyy-MM-dd")
        time_str = current_date_time.toString("hh:mm")

        self.__dict_main_widgets["lb_disp_navi_time"].setText(time_str)
        self.__dict_main_widgets["lb_disp_navi_date"].setText(date_str)

        # self.lb_disp_navi_time.setText(time_str)
        # self.lb_disp_navi_date.setText(date_str)


    def start_model_thread(self):
        self.thread_start("model_conn")#开启线程

    def start_anasys_thread(self):
        self.t_model_conn.resume()

    def stop_anasys_thread(self):
        self.t_model_conn.pause()

    def pause_anasys_thread(self):
        self.t_model_conn.pause()

    def reconnectMqtt(self):

        #有问题-----！！！！！！！！！！！！！！！！！！！！！！
        # self.thread_stop("mqtt_conn")
        # self.t_mqtt_conn = ThreadMqttConn()
        # self.thread_start("mqtt_conn")  # 开启线程
        # 如果已有worker在运行，先停止它
        worker=self.dict_thread_pool["mqtt_conn"]["worker"]
        thread=self.dict_thread_pool["mqtt_conn"]["thread"]
        if hasattr(self, 'worker') and worker:
            worker.resume()
            worker.stop()
            # 断开旧的信号连接
            try:
                thread.started.disconnect()
                worker.finished.disconnect()
                worker.progress.disconnect()
                print("-=-=-=-=-=-=ok=-=-=-=-=-=-=-=")
            except:
                print("-=-=-=-=-=-=no=-=-=-=-=-=-=-=")
                pass

        # 创建新的worker
        worker = self.t_mqtt_conn
        worker.moveToThread(thread)

        # 连接信号
        thread.started.connect(worker.run)
        worker.finished.connect(thread.quit)
        worker.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)

        # 触发started信号来运行worker
        thread.start()
        print("开始执行新的run方法")