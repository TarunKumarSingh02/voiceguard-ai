FROM python:3.13.5-slim
WORKDIR /app
COPY src ./src
COPY config ./config
COPY data ./data
COPY tests ./tests
USER 65534:65534
CMD ["python", "-m", "src.cli", "demo"]
