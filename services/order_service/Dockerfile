FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY services/order_service/ .
EXPOSE 8002
CMD ["python", "main.py"]
