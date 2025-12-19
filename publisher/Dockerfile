FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Publisher akan jalan terus mensimulasikan trafik
CMD ["python", "main.py"]