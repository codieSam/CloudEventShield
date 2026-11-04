
FROM python:3.11-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY src/ ./src/
COPY tests/ ./tests/

CMD ["python", "-m", "src.multi_scenario_runner"]
