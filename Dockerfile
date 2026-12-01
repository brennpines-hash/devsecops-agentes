# Imagen del propio sistema multiagente (corre en modo simulado por defecto).
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV MOCK_LLM=1
CMD ["python", "main.py"]
