FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
COPY services/user_service/main.py .
EXPOSE 8001
CMD ["python", "main.py"]
