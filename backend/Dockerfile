FROM python:3.12-slim
WORKDIR /srv
COPY pyproject.toml ./
RUN --mount=type=cache,target=/root/.cache/pip \
    python -c "import tomllib; p=tomllib.load(open('pyproject.toml','rb'))['project']; print(*p['dependencies'], *p['optional-dependencies']['test'], sep=chr(10))" > /tmp/requirements.txt \
    && python -m pip install --timeout 90 --retries 5 -r /tmp/requirements.txt
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
COPY tests ./tests
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
