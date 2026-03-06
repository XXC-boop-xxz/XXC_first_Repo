# 电商热点数据分析平台

基于 FastAPI + DummyJSON 的电商商品热点数据可视化仪表盘。

## 环境要求

- Python 3.8 及以上
- 网络连接（用于拉取商品数据）

## 快速开始

### 1. 克隆代码

```bash
git clone https://github.com/XXC-boop-xxz/XXC_first_Repo.git
cd XXC_first_Repo
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

> 如果速度慢，可以使用国内镜像：
> ```bash
> pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
> ```

### 3. 启动程序

```bash
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. 打开浏览器

访问 [http://localhost:8000](http://localhost:8000)

默认账号：`admin`
默认密码：`admin123`

## 项目结构

```
├── main.py              # 后端 API 入口
├── config.py            # 配置文件
├── requirements.txt     # 依赖列表
├── static/              # 前端页面
├── pages/               # 各功能页面
└── utils/               # 工具模块
    ├── douyin_api.py    # 商品数据拉取
    ├── database.py      # 数据库操作
    ├── analyzer.py      # 数据分析
    ├── scheduler.py     # 定时任务
    └── ...
```
