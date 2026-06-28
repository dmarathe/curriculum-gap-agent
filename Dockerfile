# syntax=docker/dockerfile:1

# ---- Stage 1: build the React frontend ----
FROM node:20-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json* ./
RUN npm install
COPY frontend/ ./
RUN npm run build

# ---- Stage 2: Python runtime serving API + built frontend ----
FROM python:3.11-slim AS runtime

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOST=0.0.0.0 \
    PORT=7860 \
    MODEL_PROVIDER=groq

WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install -r requirements.txt

# Backend source
COPY backend/ /app/backend/
# Built frontend (served by FastAPI at "/")
COPY --from=frontend /frontend/dist /app/frontend/dist

EXPOSE 7860

# Hugging Face Spaces (Docker) routes traffic to $PORT; default 7860.
CMD ["python", "app.py"]
