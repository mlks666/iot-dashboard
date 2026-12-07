-- 切换到指定数据库
USE iot_platform;

-- 1. 设备表：存储设备基本信息
CREATE TABLE IF NOT EXISTS devices (
    id VARCHAR(50) PRIMARY KEY COMMENT '设备ID',
    name VARCHAR(100) NOT NULL COMMENT '设备名称',
    status VARCHAR(20) DEFAULT 'offline' COMMENT '状态: online/offline',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间'
);

-- 2. 遥测数据表：存储传感器数据
CREATE TABLE IF NOT EXISTS telemetry (
    id BIGINT AUTO_INCREMENT PRIMARY KEY COMMENT '自增主键',
    device_id VARCHAR(50) NOT NULL COMMENT '设备ID',
    temperature FLOAT COMMENT '温度',
    humidity FLOAT COMMENT '湿度',
    recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '记录时间',
    FOREIGN KEY (device_id) REFERENCES devices(id)
);

-- 3. 告警表：存储设备异常事件
CREATE TABLE IF NOT EXISTS alerts (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(50),
    alert_type VARCHAR(50),
    message VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 插入一条测试设备数据
INSERT IGNORE INTO devices (id, name, status) VALUES ('device_001', '温湿度传感器 01', 'online');
