import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib

# 1.1 从Excel加载数据（假设文件名为 imu_data.xlsx）
data = pd.read_excel("products.xlsx", engine='openpyxl')  # 需要安装 openpyxl

# 1.2 检查数据
print("前5行数据:\n", data.head())
print("缺失值统计:\n", data.isnull().sum())

# 1.3 提取特征和标签
features = data[["X加速度", "Y加速度", "Z加速度"]]
labels = data["标签"]

# 1.4 滑动窗口分帧
def sliding_window(data, window_size=50, step=10):
    windows = []
    for i in range(0, len(data) - window_size, step):
        window = data.iloc[i:i+window_size].values
        windows.append(window)
    return np.array(windows)

X_windows = sliding_window(features)  # 形状: (n_windows, window_size, 3)
y_windows = sliding_window(labels)   # 形状: (n_windows, window_size)

# 1.5 聚合标签（取每帧的众数）
y_aggregated = [pd.Series(window).mode()[0] for window in y_windows]

# 1.6 提取统计特征
def extract_features(window):
    return {
        'mean_x': np.mean(window[:, 0]),
        'std_x': np.std(window[:, 0]),
        'max_y': np.max(window[:, 1]),
        'min_z': np.min(window[:, 2]),
        'energy': np.sum(window ** 2) / len(window)
    }

X_processed = np.array([list(extract_features(window).values()) for window in X_windows])

# 1.7 标准化和标签编码
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X_processed)

label_encoder = LabelEncoder()
y_encoded = label_encoder.fit_transform(y_aggregated)

X_train, X_test, y_train, y_test = train_test_split(X_scaled, y_encoded, test_size=0.2)

rf_model = RandomForestClassifier(n_estimators=200, max_depth=10)
rf_model.fit(X_train, y_train)

y_pred = rf_model.predict(X_test)
print("随机森林分类报告:\n", classification_report(y_test, y_pred, target_names=label_encoder.classes_))

# 保存随机森林模型和预处理对象
joblib.dump(rf_model, 'rf_model.pkl')
joblib.dump(scaler, 'scaler.pkl')
joblib.dump(label_encoder, 'label_encoder.pkl')