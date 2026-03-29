# 新闻语音播报系统

一个自动化的新闻语音播报系统，每天定时爬取央视新闻并转换为音频。

## 功能特性

- **自动爬取**：每天 6:00 和 18:00 自动爬取央视新闻
- **语音转换**：使用 edge-tts 将新闻转换为音频
- **Web 播放**：浏览器访问即可收听，支持图文对照
- **企业微信通知**：生成完成后发送通知
- **自动清理**：保留 2 天数据，超期自动删除

## 项目结构

```
news-tts-project/
├── main.py              # FastAPI 主程序
├── config.py            # 配置文件
├── scheduler.py         # 定时任务调度器
├── requirements.txt     # Python 依赖
├── .env                 # 环境变量配置
├── scrapers/            # 爬虫模块
│   ├── cctv.py         # 央视新闻爬虫
│   └── toutiao.py      # 今日头条爬虫
├── services/            # 服务模块
│   ├── tts.py          # TTS 音频生成
│   ├── cleaner.py      # 文本清洗筛选
│   ├── database.py     # 数据库操作
│   └── notifier.py     # 企业微信通知
├── templates/           # 前端页面
│   └── index.html
├── audio_files/         # 音频文件存储
└── logs/               # 日志目录
```

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

编辑 `.env` 文件：

```bash
# 企业微信 Webhook URL（可选）
WECHAT_WEBHOOK_URL=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx
```

### 3. 启动服务

**Windows:**
```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8081
```

**Linux/Mac:**
```bash
uvicorn main:app --host 0.0.0.0 --port 8081
```

### 4. 访问服务

打开浏览器访问：http://localhost:8081

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/` | GET | 主页 |
| `/api/audio/{date}/{period}` | GET | 获取音频文件 |
| `/api/news/{date}/{period}` | GET | 获取新闻文字内容 |
| `/api/dates` | GET | 获取可用日期列表 |
| `/api/health` | GET | 健康检查 |

## 配置说明

### 语音配置

在 `config.py` 中修改：

```python
TTS_VOICE = "zh-CN-XiaohanNeural"  # 音色
TTS_RATE = "+0%"                    # 语速
TTS_PITCH = "+0Hz"                  # 音调
TTS_VOLUME = "+0%"                  # 音量
```

### 定时任务配置

在 `.env` 文件中修改：

```bash
MORNING_CRON=0 6 * * *    # 早间任务时间
EVENING_CRON=0 18 * * *   # 晚间任务时间
RETENTION_DAYS=2          # 数据保留天数
```

## 企业微信通知配置

1. 企业微信创建一个群（可以只拉自己）
2. 群设置 → 添加群机器人 → 新建
3. 复制 Webhook URL
4. 粘贴到 `.env` 文件的 `WECHAT_WEBHOOK_URL` 配置项

## 部署到服务器

### 使用 pm2（推荐）

```bash
# 安装 Node.js 和 pm2
npm install -g pm2

# 启动服务
pm2 start "python -m uvicorn main:app --host 0.0.0.0 --port 8081" --name news-tts

# 开机自启
pm2 startup
pm2 save
```

### 使用 systemd

```bash
# 创建服务文件 /etc/systemd/system/news-tts.service
[Unit]
Description=News TTS Service
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/news-tts-project
ExecStart=/usr/bin/python3.11 -m uvicorn main:app --host 0.0.0.0 --port 8081
Restart=always

[Install]
WantedBy=multi-user.target

# 启动服务
systemctl enable news-tts
systemctl start news-tts
systemctl status news-tts
```

## 故障排除

### 1. edge-tts 无法生成音频

- 检查网络连接（需要访问微软服务）
- 检查语音配置是否正确
- 查看日志文件

### 2. 爬虫无法获取数据

- 检查目标网站是否可访问
- 检查请求头配置
- 可能需要更新页面解析逻辑

### 3. 端口被占用

修改 `.env` 文件中的 `PORT` 配置：
```bash
PORT=8082
```

## 技术栈

- **后端框架**: FastAPI + uvicorn
- **定时任务**: APScheduler
- **TTS 引擎**: edge-tts
- **数据库**: SQLite
- **爬虫**: requests + BeautifulSoup
- **前端**: HTML5 + JavaScript（原生）

## 注意事项

1. 本项目仅供个人学习使用
2. 请注意新闻版权问题
3. 请遵守目标网站的 robots.txt 协议
4. 不要用于商业用途

## License

MIT License
