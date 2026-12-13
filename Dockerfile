FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    SAFEPLATE_DB=/data/safeplate.db HOME=/home/app

RUN useradd --create-home --uid 1000 app && mkdir -p /data && chown app /data
WORKDIR /srv
RUN chown app /srv
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app . .
USER app
# Download the local embedding model and build the retrieval index at build time,
# so the container needs no network for retrieval.
RUN python -c "from safeplate.retrieval import get_retriever; r = get_retriever(); print(len(r.all_ids()), 'docs indexed')"

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
