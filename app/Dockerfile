FROM python:3.12-slim

WORKDIR /app
COPY app.py .

ENV APP_HOST=0.0.0.0
ENV APP_PORT=8080
ENV APP_READY=true

EXPOSE 8080
CMD ["python", "app.py"]
