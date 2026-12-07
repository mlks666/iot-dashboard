# 🌐 IoT 智能监控大屏 (IoT Dashboard)

一个基于 FastAPI、EMQX、React 和 Docker Compose 的工业物联网监控平台，支持 MQTT 遥测接入、Redis 设备影子与心跳、温度阈值告警，以及 ECharts 实时趋势大屏。

## 🏗️ 系统架构

```text
[设备 / Python 模拟器]
        │ MQTT telemetry
        ▼
[EMQX 5.3] ── MQTT 订阅 ──► [FastAPI + Paho MQTT]
                                  ├──► [MySQL：设备、遥测历史、告警]
                                  └──► [Redis：最新数据、10 秒在线心跳]
                                           │
                                           │ REST API
                                           ▼
                              [React + Vite + ECharts 大屏]
```

## 🛠️ 技术栈

- **前端**：React 19、Vite 8、ECharts 6、Axios
- **后端**：Python、FastAPI、Uvicorn、aiomysql、Paho MQTT、Redis asyncio
- **中间件**：EMQX 5.3、MySQL 8.0、Redis 7.2
- **部署与工具**：Docker Compose、Git

## 📁 目录结构

```text
iot-dashboard/
├── backend/
│   ├── .env.example
│   ├── database.py
│   ├── main.py
│   ├── mqtt_client.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── App.css
│   │   └── index.css
│   └── package.json
├── simulator/
│   ├── device_sim.py
│   └── benchmark_sim.py
├── docs/
│   ├── schema.sql
│   └── screenshots/
├── docker-compose.yml
└── README.md
```

## 🚀 快速启动

前提：安装 Docker Compose、Python 和 Node.js。以下命令以 Windows PowerShell 为例；macOS/Linux 用户可将虚拟环境激活命令替换为 `source venv/bin/activate`。

### 1. 启动 MySQL、Redis 和 EMQX

在项目根目录运行：

```powershell
docker compose up -d
```

默认端口：MySQL `3307`、Redis `6379`、MQTT `1883`、EMQX Dashboard `18083`。

### 2. 初始化数据库

在项目根目录运行以下命令导入设备、遥测和告警表：

```powershell
cmd /c "docker exec -i iot-mysql mysql --default-character-set=utf8mb4 -uroot -proot123 iot_platform < docs\schema.sql"
```

项目附带的 `backend/.env` 需与本地 Docker 配置匹配；没有该文件时，可从 `backend/.env.example` 复制后按需修改。

### 3. 安装并启动后端

```powershell
Set-Location .\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

API 文档：<http://127.0.0.1:8000/docs>

### 4. 启动设备模拟器

在新终端窗口、项目根目录运行：

```powershell
Set-Location .\simulator
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install paho-mqtt
python .\device_sim.py
```

### 5. 运行 50 设备压测（可选）

在模拟器终端中停止单设备模拟器，或使用另一个已安装 `paho-mqtt` 的终端：

```powershell
python .\benchmark_sim.py
```

模拟器默认启动 50 个线程，每台设备每 2 秒发布一次；按 `Ctrl+C` 停止。也可运行有时限的测试，例如 `python .\benchmark_sim.py --duration-seconds 10`。压测设备的 MQTT client ID 与设备 ID 相同，便于处理 EMQX 断连事件。

### 6. 启动前端大屏

在新终端窗口、项目根目录运行：

```powershell
Set-Location .\frontend
npm install
npm run dev
```

访问 <http://localhost:5173>。页面每 3 秒轮询设备统计和 `device_001` 最近 50 条历史数据。浏览器控制台会记录各 API 请求耗时。

## ✨ 核心功能与 API

- **设备接入**：订阅 `iot/device/+/telemetry`，接收设备温度和湿度数据。
- **设备影子与离线判定**：Redis Hash 保存最新读数；在线键使用 10 秒 TTL。EMQX 断连事件可立即更新设备状态，统计接口也会根据过期心跳同步离线状态。
- **温度告警**：温度高于 `28℃` 时写入 MySQL `alerts` 表。
- **实时大屏**：显示在线设备数、温度、湿度及温湿度趋势。

| 接口 | 说明 |
| --- | --- |
| `GET /` | 服务健康检查 |
| `GET /api/stat` | 设备总数与在线设备数 |
| `GET /api/history/{device_id}` | 指定设备最近 50 条遥测记录 |
| `GET /api/alerts` | 最近 20 条告警 |

## 📈 量化指标与性能测试

本机一次 50 设备、每台配置为每 2 秒上报的 6 秒测试窗口中，MySQL 观察到新增 192 条遥测记录和 95 条温度告警；`/api/alerts` 返回 20 条（接口上限）。停止测试并等待心跳过期后，50 个压测设备均判定离线。该次测试未隔离其他本机活动，不作为稳定吞吐量或容量上限。

前端浏览器每种场景各采样 3 次 API 请求耗时：

| 场景 | `/api/stat` 平均 | `/api/history/device_001` 平均 |
| --- | ---: | ---: |
| 无压测 | 42.5 ms | 25.6 ms |
| 50 设备压测期间 | 35.1 ms | 16.4 ms |

样本量较小且本地环境存在波动。以上为浏览器到 API 的请求耗时，不代表设备发布到数据库落库或屏幕展示的端到端延迟，也不构成性能保证。

## 🖼️ 系统截图

| 运行中的监控大屏 | EMQX 集群概览 |
| --- | --- |
| ![监控大屏](./docs/screenshots/dashboard.png) | ![EMQX 集群概览](./docs/screenshots/emqx-dashboard.png) |

| FastAPI 接口文档 | 告警 API 响应 |
| --- | --- |
| ![FastAPI 接口文档](./docs/screenshots/fastapi-docs.png) | ![告警 API 响应](./docs/screenshots/alerts-api.png) |

EMQX 截图为集群概览页面快照；截图时压测已结束，页面显示的是当时的连接状态。

## 🔮 后续优化方向

1. 将当前 REST 轮询改为 WebSocket 或 SSE 推送。
2. 为 REST API 和 MQTT 设备接入增加认证与授权。
3. 增加遥测数据保留策略和定期清理任务。
