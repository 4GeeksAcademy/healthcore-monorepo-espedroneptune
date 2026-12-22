FROM python:3.12-slim

ENV UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

ENV PYTHONPATH=/workspace

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir uv \
    && uv pip install --system -r /tmp/requirements.txt

COPY . ./services

EXPOSE 8000

CMD ["uvicorn", "services.healthcore_api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
