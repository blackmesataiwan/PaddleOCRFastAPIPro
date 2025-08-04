# 使用 Python 3.12 slim 基础镜像
FROM python:3.12-slim-bullseye

# 暴露端口
EXPOSE 8000

# 设置工作目录
WORKDIR /app

# 复制依赖文件并安装系统依赖
COPY requirements.txt /app/requirements.txt
COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

# 安装系统依赖
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        ccache \
        libgl1 \
        libgomp1 \
        libglib2.0-0 \
        libsm6 \
        libxrender1 \
        libxext6 && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
RUN uv pip install --system --no-cache-dir -r requirements.txt && \
    uv pip install --system --no-cache-dir setuptools

# 安装 paddleocr GPU 依赖
RUN uv pip install --system --no-cache-dir paddlepaddle==3.0.0 && \
    uv pip install --system --no-cache-dir paddleocr

# 复制项目文件
COPY . /app

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--workers", "2", "--log-config", "./log_conf.yaml"]
