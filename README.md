# IoT 智能监控平台

## 启动服务

1. 在项目根目录启动 MySQL、Redis 和 EMQX：

   ```powershell
   docker compose up -d
   ```

2. 如果现有数据库尚未建告警表，执行：

   ```powershell
   docker exec iot-mysql mysql -uroot -proot123 iot_platform -e "CREATE TABLE IF NOT EXISTS alerts (id BIGINT AUTO_INCREMENT PRIMARY KEY, device_id VARCHAR(50), alert_type VARCHAR(50), message VARCHAR(255), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);"
   ```

   新建环境可通过 `docs/schema.sql` 初始化完整表结构。

3. 安装并启动后端：

   ```powershell
   python -m pip install -r .\backend\requirements.txt
   Set-Location .\backend
   python -m uvicorn main:app --reload
   ```

4. 在另一个终端启动前端和压测设备：

   ```powershell
   Set-Location .\frontend
   npm run dev
   ```

   ```powershell
   # 在项目根目录运行
   python .\simulator\benchmark_sim.py
   ```

压测模拟器启动 50 个设备线程，每台设备每 2 秒发布一次数据。按 `Ctrl+C` 停止。模拟器使用的 MQTT client ID 与设备 ID 一致，以便 EMQX 断连事件能够立即更新对应设备状态；没有收到断连事件时，Redis 的 10 秒心跳 TTL 仍会使设备离线。

## 告警与接口

- 温度高于 28℃ 时，遥测记录会同时生成 `HIGH_TEMP` 告警。
- `GET http://127.0.0.1:8000/api/alerts` 返回最近 20 条告警。
- `GET http://127.0.0.1:8000/api/stat` 返回设备总数和当前在线数。
- `GET http://127.0.0.1:8000/api/history/device_1` 返回设备历史遥测数据。
- `http://127.0.0.1:8000/docs` 提供接口交互文档。

## 性能测试记录

压测脚本配置为 50 台设备、每台每 2 秒上报一次。本机一次 6 秒运行中，MySQL 新增了 192 条遥测记录和 95 条温度告警，`/api/alerts` 返回 20 条（接口上限）。停止模拟器并等待心跳过期后，50 台压测设备均判定离线。

前端浏览器各采样 3 次 API 请求耗时：无压测时 `/api/stat` 平均 42.5 ms、`/api/history/device_001` 平均 25.6 ms；50 台设备压测期间分别平均 35.1 ms 和 16.4 ms。样本量较小且本地环境波动明显，这些仅为一次观察值，不代表稳定性能或端到端（设备发布至数据库落库）延迟。

## 截图

- [监控大屏](./docs/screenshots/dashboard.png)
- [EMQX 集群概览](./docs/screenshots/emqx-dashboard.png)
- [FastAPI 接口文档](./docs/screenshots/fastapi-docs.png)
- [告警接口响应](./docs/screenshots/alerts-api.png)