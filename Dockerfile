FROM python:3.12-slim-bookworm
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 BONDAM_DB=/state/cases.sqlite
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && mkdir /state && chown 10001:10001 /state
COPY runtime.txt .
RUN pip install --no-cache-dir -r runtime.txt
COPY rules.py rules.json app.py access.py ensemble.py explain.py report_pdf.py pathology.py ./
COPY static static
COPY artifacts artifacts
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=20s --start-period=40s --timeout=8s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health',timeout=6)"
CMD ["waitress-serve","--listen=0.0.0.0:8080","--threads=3","app:app"]
