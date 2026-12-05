FROM acrapertus8e27a79552.azurecr.io/selfhost/apertus-8b@sha256:5286e9baa074289caa4b6d8995c8580a6ab184c2e0db18e2fc7f4a0ed57abace
WORKDIR /opt/foster-model
ENV HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 PYTHONDONTWRITEBYTECODE=1
COPY checkpoint.json config.py model.py server.py test_snapshot.py test_server.py ./
USER 65534:65534
RUN python3 -m unittest -v && python3 -c "from transformers import Apertus1p5ForConditionalGeneration"
ENTRYPOINT ["python3", "server.py"]
CMD []
