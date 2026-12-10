FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN groupadd -r aurora && useradd -r -g aurora aurora

COPY app.py config.py ./

RUN mkdir -p /var/lib/aurora/tmp && \
    chown -R aurora:aurora /var/lib/aurora

USER aurora

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
