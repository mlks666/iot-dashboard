import { useEffect, useRef, useState } from 'react'
import axios from 'axios'
import * as echarts from 'echarts'
import './App.css'

const API_BASE_URL = 'http://127.0.0.1:8000'
const REFRESH_INTERVAL = 3000

async function getWithLatency(path) {
  const startedAt = performance.now()
  try {
    return await axios.get(`${API_BASE_URL}${path}`)
  } finally {
    console.log(`API 延迟 ${path}: ${(performance.now() - startedAt).toFixed(2)} ms`)
  }
}

function formatTime(value) {
  const date = new Date(value.includes('T') ? value : value.replace(' ', 'T'))
  return Number.isNaN(date.getTime())
    ? value
    : date.toLocaleTimeString('zh-CN', { hour12: false })
}

function App() {
  const [stats, setStats] = useState({ total_devices: 0, online_devices: 0 })
  const [latestData, setLatestData] = useState(null)
  const [lastUpdated, setLastUpdated] = useState(null)
  const [error, setError] = useState('')
  const chartRef = useRef(null)
  const chartInstance = useRef(null)

  useEffect(() => {
    const chart = echarts.init(chartRef.current, 'dark')
    chartInstance.current = chart
    let active = true
    let fetching = false

    const updateData = async () => {
      if (fetching) return
      fetching = true

      try {
        const [statRes, historyRes] = await Promise.all([
          getWithLatency('/api/stat'),
          getWithLatency('/api/history/device_001'),
        ])

        if (!active) return

        setStats({
          total_devices: statRes.data.total_devices,
          online_devices: statRes.data.online_devices,
        })
        const historyData = historyRes.data.data

        if (historyData.length > 0) {
          const latest = historyData[0]
          setLatestData({
            temperature: latest.temperature,
            humidity: latest.humidity,
          })
        }

        const chartHistory = [...historyData].reverse()
        chart.setOption({
          backgroundColor: 'transparent',
          animationDuration: 500,
          tooltip: { trigger: 'axis' },
          legend: {
            data: ['温度 (℃)', '湿度 (%)'],
            textStyle: { color: '#a8b5c8' },
            top: 4,
          },
          grid: { left: 18, right: 24, top: 48, bottom: 12, containLabel: true },
          xAxis: {
            type: 'category',
            boundaryGap: false,
            data: chartHistory.map((item) => formatTime(item.time)),
            axisLabel: { color: '#75849b' },
            axisLine: { lineStyle: { color: '#25354a' } },
            axisTick: { show: false },
          },
          yAxis: {
            type: 'value',
            axisLabel: { color: '#75849b' },
            splitLine: { lineStyle: { color: '#1d2b3d' } },
          },
          graphic: chartHistory.length
            ? []
            : [{
                type: 'text',
                left: 'center',
                top: 'middle',
                style: { text: '暂无遥测数据', fill: '#75849b', fontSize: 14 },
              }],
          series: [
            {
              name: '温度 (℃)',
              type: 'line',
              smooth: true,
              showSymbol: false,
              data: chartHistory.map((item) => item.temperature),
              itemStyle: { color: '#42e8c2' },
              lineStyle: { width: 3 },
              areaStyle: { color: 'rgba(66, 232, 194, 0.12)' },
            },
            {
              name: '湿度 (%)',
              type: 'line',
              smooth: true,
              showSymbol: false,
              data: chartHistory.map((item) => item.humidity),
              itemStyle: { color: '#6ca8ff' },
              lineStyle: { width: 3 },
              areaStyle: { color: 'rgba(108, 168, 255, 0.10)' },
            },
          ],
        })
        setLastUpdated(new Date())
        setError('')
      } catch (err) {
        if (active) {
          console.error('获取数据失败:', err)
          setError('无法连接后端，请确认服务已启动')
        }
      } finally {
        fetching = false
      }
    }

    const handleResize = () => chart.resize()
    window.addEventListener('resize', handleResize)
    updateData()
    const interval = window.setInterval(updateData, REFRESH_INTERVAL)

    return () => {
      active = false
      window.clearInterval(interval)
      window.removeEventListener('resize', handleResize)
      chart.dispose()
      chartInstance.current = null
    }
  }, [])

  const formatMetric = (value) => (value == null ? '--' : Number(value).toFixed(1))

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div className="brand-mark" aria-hidden="true">I</div>
        <div className="header-title">
          <p className="eyebrow">INDUSTRIAL IOT · MONITORING CENTER</p>
          <h1>IoT 智能监控大屏</h1>
        </div>
        <div className={`connection-status ${error ? 'is-error' : ''}`}>
          <span className="status-dot" />
          <span>{error ? '连接异常' : '实时监控'}</span>
          <span className="header-divider" />
          <span>{lastUpdated ? lastUpdated.toLocaleTimeString('zh-CN', { hour12: false }) : '--:--:--'}</span>
        </div>
      </header>

      <main className="dashboard-content">
        {error && <div className="error-banner" role="status">{error}</div>}

        <section className="metrics-grid" aria-label="实时设备数据">
          <article className="metric-card devices-card">
            <div className="metric-heading">
              <span className="metric-icon device-icon" aria-hidden="true">▦</span>
              <span>在线设备</span>
              <span className="metric-tag">DEVICES</span>
            </div>
            <div className="metric-value">
              {stats.online_devices}
              <span className="metric-total"> / {stats.total_devices}</span>
            </div>
            <div className="metric-footnote">
              <span className="mini-status-dot" />
              当前在线 / 设备总数
            </div>
          </article>

          <article className="metric-card temperature-card">
            <div className="metric-heading">
              <span className="metric-icon temperature-icon" aria-hidden="true">⌁</span>
              <span>当前温度</span>
              <span className="metric-tag">TEMPERATURE</span>
            </div>
            <div className="metric-value">
              {formatMetric(latestData?.temperature)}
              <span className="metric-unit">℃</span>
            </div>
            <div className="metric-footnote">设备 · device_001</div>
          </article>

          <article className="metric-card humidity-card">
            <div className="metric-heading">
              <span className="metric-icon humidity-icon" aria-hidden="true">◌</span>
              <span>当前湿度</span>
              <span className="metric-tag">HUMIDITY</span>
            </div>
            <div className="metric-value">
              {formatMetric(latestData?.humidity)}
              <span className="metric-unit">%</span>
            </div>
            <div className="metric-footnote">设备 · device_001</div>
          </article>
        </section>

        <section className="chart-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">LIVE TELEMETRY</p>
              <h2>温湿度趋势</h2>
            </div>
            <div className="chart-device">
              <span className="mini-status-dot" />
              DEVICE_001
              <span className="chart-period">最近 50 条</span>
            </div>
          </div>
          <div className="chart-area" ref={chartRef} />
        </section>

        <footer className="dashboard-footer">
          <span>数据每 3 秒自动刷新</span>
          <span>IoT PLATFORM <i /> LIVE DATA</span>
        </footer>
      </main>
    </div>
  )
}

export default App
