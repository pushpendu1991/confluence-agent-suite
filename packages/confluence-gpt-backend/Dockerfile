FROM python:3.11-slim

WORKDIR /app

COPY packages/confluence-core /app/packages/confluence-core
COPY packages/confluence-gpt-backend /app/packages/confluence-gpt-backend
COPY CONTENT_GROUNDING.md /app/CONTENT_GROUNDING.md

RUN pip install --no-cache-dir /app/packages/confluence-core
RUN pip install --no-cache-dir /app/packages/confluence-gpt-backend

EXPOSE 8000

CMD ["uvicorn", "confluence_gpt.app:app", "--host", "0.0.0.0", "--port", "8000"]
