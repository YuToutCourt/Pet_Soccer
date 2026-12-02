# Bot Discord (bot.py) : voir docker-compose.yml et discord_bot/README.md
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONIOENCODING=utf-8
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py .
RUN useradd --system --no-create-home petsoccer
USER petsoccer
CMD ["python", "-u", "bot.py"]
