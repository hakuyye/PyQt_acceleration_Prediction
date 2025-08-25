import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.impute import SimpleImputer
import matplotlib.pyplot as plt
import seaborn as sns
import joblib
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QHBoxLayout, QPushButton, QLabel, QTextEdit,
                             QFileDialog, QComboBox, QSpinBox, QGroupBox)
from PyQt5.QtCore import Qt
import warnings

warnings.filterwarnings('ignore')


class SensorDataAnalyzer:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self.label_encoder = LabelEncoder()
        self.feature_columns = []

    def load_and_preprocess_data(self, file_path):
        """加载并预处理数据"""
        # 读取数据
        df = pd.read_excel(file_path)

        # 处理时间戳（移除开头的单引号并转换为数值）
        df['created_at'] = pd.to_numeric(df['created_at'].str.replace("'", ""), errors='coerce')

        # 创建时间特征
        df['datetime'] = pd.to_datetime(df['created_at'], unit='ms')
        df['hour'] = df['datetime'].dt.hour
        df['minute'] = df['datetime'].dt.minute
        df['second'] = df['datetime'].dt.second

        # 计算时间差（以秒为单位）
        df['time_diff'] = df['created_at'].diff().fillna(0) / 1000  # 转换为秒

        # 计算加速度的统计特征
        df['acc_magnitude'] = np.sqrt(df['x_acc'] ** 2 + df['y_acc'] ** 2 + df['z_acc'] ** 2)

        # 创建滚动窗口特征
        window_size = 5
        for col in ['x_acc', 'y_acc', 'z_acc', 'acc_magnitude']:
            df[f'{col}_mean'] = df[col].rolling(window=window_size).mean()
            df[f'{col}_std'] = df[col].rolling(window=window_size).std()
            df[f'{col}_max'] = df[col].rolling(window=window_size).max()
            df[f'{col}_min'] = df[col].rolling(window=window_size).min()

        # 填充滚动窗口产生的NaN值
        df = df.fillna(method='bfill')

        # 选择特征列
        self.feature_columns = [
            'x_acc', 'y_acc', 'z_acc', 'acc_magnitude', 'time_diff',
            'x_acc_mean', 'y_acc_mean', 'z_acc_mean', 'acc_magnitude_mean',
            'x_acc_std', 'y_acc_std', 'z_acc_std', 'acc_magnitude_std',
            'x_acc_max', 'y_acc_max', 'z_acc_max', 'acc_magnitude_max',
            'x_acc_min', 'y_acc_min', 'z_acc_min', 'acc_magnitude_min',
            'hour', 'minute', 'second'
        ]

        # 编码标签
        df['label_encoded'] = self.label_encoder.fit_transform(df['label'])

        return df

    def train_model(self, df, test_size=0.2, n_estimators=100):
        """训练模型"""
        X = df[self.feature_columns]
        y = df['label_encoded']

        # 划分训练测试集
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42, stratify=y
        )

        # 标准化特征
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)

        # 训练随机森林模型
        self.model = RandomForestClassifier(
            n_estimators=n_estimators,
            random_state=42,
            class_weight='balanced'  # 处理类别不平衡
        )
        self.model.fit(X_train_scaled, y_train)

        # 评估模型
        y_pred = self.model.predict(X_test_scaled)
        accuracy = accuracy_score(y_test, y_pred)

        # 交叉验证
        cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=5)

        return accuracy, cv_scores.mean(), classification_report(y_test, y_pred,
                                                                 target_names=self.label_encoder.classes_)

    def predict_new_data(self, new_data):
        """预测新数据"""
        if self.model is None:
            raise ValueError("模型尚未训练，请先训练模型")

        # 确保新数据包含所有必要的特征
        missing_cols = set(self.feature_columns) - set(new_data.columns)
        for col in missing_cols:
            new_data[col] = 0  # 添加缺失的特征列并填充默认值

        # 选择正确的特征列
        X_new = new_data[self.feature_columns]

        # 标准化
        X_new_scaled = self.scaler.transform(X_new)

        # 预测
        predictions_encoded = self.model.predict(X_new_scaled)
        predictions = self.label_encoder.inverse_transform(predictions_encoded)

        # 预测概率
        probabilities = self.model.predict_proba(X_new_scaled)

        return predictions, probabilities

    def save_model(self, file_path):
        """保存模型"""
        if self.model is None:
            raise ValueError("没有模型可保存")
        joblib.dump({
            'model': self.model,
            'scaler': self.scaler,
            'label_encoder': self.label_encoder,
            'feature_columns': self.feature_columns
        }, file_path)

    def load_model(self, file_path):
        """加载模型"""
        data = joblib.load(file_path)
        self.model = data['model']
        self.scaler = data['scaler']
        self.label_encoder = data['label_encoder']
        self.feature_columns = data['feature_columns']
        return True


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.analyzer = SensorDataAnalyzer()
        self.df = None
        self.initUI()

    def initUI(self):
        self.setWindowTitle('传感器数据分析器')
        self.setGeometry(100, 100, 800, 600)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout()
        central_widget.setLayout(layout)

        # 文件操作区域
        file_group = QGroupBox("文件操作")
        file_layout = QVBoxLayout()

        self.load_btn = QPushButton("加载数据文件")
        self.load_btn.clicked.connect(self.load_file)
        file_layout.addWidget(self.load_btn)

        self.train_btn = QPushButton("训练模型")
        self.train_btn.clicked.connect(self.train_model)
        self.train_btn.setEnabled(False)
        file_layout.addWidget(self.train_btn)

        self.save_model_btn = QPushButton("保存模型")
        self.save_model_btn.clicked.connect(self.save_model)
        self.save_model_btn.setEnabled(False)
        file_layout.addWidget(self.save_model_btn)

        self.load_model_btn = QPushButton("加载模型")
        self.load_model_btn.clicked.connect(self.load_model)
        file_layout.addWidget(self.load_model_btn)

        file_group.setLayout(file_layout)
        layout.addWidget(file_group)

        # 参数设置区域
        params_group = QGroupBox("模型参数")
        params_layout = QHBoxLayout()

        params_layout.addWidget(QLabel("测试集比例:"))
        self.test_size_spin = QSpinBox()
        self.test_size_spin.setRange(10, 40)
        self.test_size_spin.setValue(20)
        self.test_size_spin.setSuffix("%")
        params_layout.addWidget(self.test_size_spin)

        params_layout.addWidget(QLabel("树的数量:"))
        self.n_estimators_spin = QSpinBox()
        self.n_estimators_spin.setRange(10, 500)
        self.n_estimators_spin.setValue(100)
        params_layout.addWidget(self.n_estimators_spin)

        params_layout.addStretch()
        params_group.setLayout(params_layout)
        layout.addWidget(params_group)

        # 结果显示区域
        result_group = QGroupBox("结果")
        result_layout = QVBoxLayout()

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        result_layout.addWidget(self.result_text)

        result_group.setLayout(result_layout)
        layout.addWidget(result_group)

    def load_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开数据文件", "", "Excel Files (*.xlsx *.xls)"
        )
        if file_path:
            try:
                self.df = self.analyzer.load_and_preprocess_data(file_path)
                self.result_text.append(f"数据加载成功！共 {len(self.df)} 条记录")
                self.result_text.append(f"标签分布:\n{self.df['label'].value_counts().to_string()}")
                self.train_btn.setEnabled(True)
            except Exception as e:
                self.result_text.append(f"加载数据时出错: {str(e)}")

    def train_model(self):
        if self.df is None:
            self.result_text.append("请先加载数据")
            return

        try:
            test_size = self.test_size_spin.value() / 100
            n_estimators = self.n_estimators_spin.value()

            accuracy, cv_score, report = self.analyzer.train_model(
                self.df, test_size, n_estimators
            )

            self.result_text.append("模型训练完成！")
            self.result_text.append(f"测试集准确率: {accuracy:.4f}")
            self.result_text.append(f"交叉验证平均得分: {cv_score:.4f}")
            self.result_text.append("分类报告:")
            self.result_text.append(report)

            self.save_model_btn.setEnabled(True)

        except Exception as e:
            self.result_text.append(f"训练模型时出错: {str(e)}")

    def save_model(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存模型", "", "Model Files (*.pkl)"
        )
        if file_path:
            try:
                self.analyzer.save_model(file_path)
                self.result_text.append("模型保存成功！")
            except Exception as e:
                self.result_text.append(f"保存模型时出错: {str(e)}")

    def load_model(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "加载模型", "", "Model Files (*.pkl)"
        )
        if file_path:
            try:
                self.analyzer.load_model(file_path)
                self.result_text.append("模型加载成功！")
            except Exception as e:
                self.result_text.append(f"加载模型时出错: {str(e)}")


if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())