FROM python:3.12-slim

# Set the Python path to /app so that it can find ai_core and model modules
ENV PYTHONPATH=/app

WORKDIR /app

# We are building from the repository root, so paths need to be adjusted
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the specific folders needed for the backend
COPY backend/ ./backend/
COPY model/ ./model/

# Change working directory so 'app.main:app' and 'app.workers.worker' can be run directly
WORKDIR /app/backend

# Copy start script to run both FastAPI and Worker
COPY backend/start.sh .
RUN chmod +x start.sh

CMD ["./start.sh"]