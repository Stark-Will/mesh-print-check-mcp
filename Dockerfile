FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY mesh_print_check ./mesh_print_check
RUN pip install --no-cache-dir .
ENTRYPOINT ["mesh-print-check-mcp"]
