FROM python:3.12-slim
WORKDIR /app
COPY universal.py sentinel.py scan_progress.py report_advice.py ai_engine.py scan_ai.py sentinel_cli.py reputation.py combined_reputation.py web_server.py dashboard.html universal_dashboard.html ./
COPY rules/ rules/
COPY web/ web/
RUN mkdir -p /input /reports && chown 10001:10001 /reports
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 HOME=/tmp
EXPOSE 8000
CMD ["python","web_server.py","--container","--input","/input","--out","/reports"]
