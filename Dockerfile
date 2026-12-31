# Stage 1: build the React app into plain HTML, CSS and JS files.
FROM node:24-alpine AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

# Stage 2: the Python server, which also serves the files built above.
FROM python:3.12-slim
WORKDIR /project/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app ./app
COPY --from=frontend /frontend/dist /project/frontend/dist
# Not root, so a break-in can't take over the container. This user can write to the
# backend folder only, for the SQLite file used when DATABASE_URL isn't set.
RUN useradd --no-create-home app && chown app /project/backend
USER app
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-server-header"]
