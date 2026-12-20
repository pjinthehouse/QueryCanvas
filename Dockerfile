FROM python:3.12-slim
WORKDIR /app
ARG WITH_MODEL=0
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd --create-home --uid 1000 canvas
RUN if [ "$WITH_MODEL" = "1" ]; then pip install --no-cache-dir --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38; fi
COPY --chown=canvas:canvas . .
RUN chown canvas:canvas /app
USER canvas
RUN python seed.py
RUN if [ "$WITH_MODEL" = "1" ]; then python download.py; fi
EXPOSE 7860
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","7860"]
