# 华为云 AgentArts 智能体运行时 ARM64 镜像（赛博小镇 MVP）
FROM python:3.11-slim

ARG PIP_INDEX_URL=https://pypi.org/simple

ENV DOCKER_CONTAINER=true \
    HUAWEICLOUD_SDK_REGION=cn-southwest-2 \
    PORT=8080 \
    API_HOST=0.0.0.0 \
    MEMORY_DATA_DIR=/tmp/memory_data \
    LOGS_DIR=/tmp/logs \
    ENABLE_BACKGROUND_REFRESH=false \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i "${PIP_INDEX_URL}"

COPY . .

# 构建阶段自检核心模块导入，提前暴露依赖异常
RUN python -c "import main; print('AgentArts FastAPI app import OK')"

EXPOSE 8080

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8080"]
