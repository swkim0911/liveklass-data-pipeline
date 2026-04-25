FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
# pip 캐시를 저장하지 않아 이미지 크기를 줄인다.
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN chmod +x run_pipeline.sh

CMD ["./run_pipeline.sh"]
