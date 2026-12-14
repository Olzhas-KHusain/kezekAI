FROM python:3.12-slim AS build
WORKDIR /build
COPY pyproject.toml ./
RUN --mount=type=cache,target=/root/.cache/pip \
    python -m venv /opt/venv \
    && python -c "import tomllib; print(*tomllib.load(open('pyproject.toml','rb'))['project']['dependencies'], sep=chr(10))" > requirements.txt \
    && /opt/venv/bin/pip install --timeout 90 --retries 5 -r requirements.txt

FROM python:3.12-slim AS runtime
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY --from=build /opt/venv /opt/venv
COPY app ./app
COPY migrations ./migrations
COPY alembic.ini ./
USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

FROM runtime AS test
USER root
COPY pyproject.toml ./
RUN --mount=type=cache,target=/root/.cache/pip \
    python -c "import tomllib; print(*tomllib.load(open('pyproject.toml','rb'))['project']['optional-dependencies']['test'], sep=chr(10))" > /tmp/requirements-test.txt \
    && pip install --timeout 90 --retries 5 -r /tmp/requirements-test.txt \
    && rm /tmp/requirements-test.txt
COPY tests ./tests
ENV PYTEST_ADDOPTS="-o cache_dir=/tmp/pytest-cache"
USER 10001:10001

FROM runtime AS production
