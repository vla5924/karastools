FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

ARG SETUPTOOLS_SCM_PRETEND_VERSION_FOR_KARASTOOLS=0.0.0
ENV SETUPTOOLS_SCM_PRETEND_VERSION_FOR_KARASTOOLS=${SETUPTOOLS_SCM_PRETEND_VERSION_FOR_KARASTOOLS}

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 10001 karas \
    && mkdir -p /usr/local/var/alice-instance \
    && chown -R karas:karas /usr/local/var/alice-instance

USER karas

EXPOSE 5924

CMD ["python", "-m", "karastools.tools.alice"]
