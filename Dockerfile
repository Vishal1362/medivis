FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -M web && mkdir /data && chown web /data
COPY app.py .
COPY templates templates
COPY static static
USER web
ENV DATA_DIR=/data BIND=0.0.0.0 PORT=5000
EXPOSE 5000
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:5000/ready',timeout=3)"
CMD ["python","app.py"]
