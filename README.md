# Foster Apertus 8B

Run the pinned `swiss-ai/Apertus-v1.5-8B` release with native CUDA NF4 inference. Supply a read-only snapshot directory containing exactly the files listed in [checkpoint.json](checkpoint.json). The service verifies every manifest and checkpoint digest during startup.

## Linux CUDA deployment

`docker-compose.yml` is a local-development manifest. Use a separately reviewed deployment configuration for production. Copy `.env.example` to the ignored local `.env`, set `FOSTER_SNAPSHOT_SOURCE` to the absolute checkpoint directory, and adjust the CPU and memory limits for the Linux NVIDIA host. The host needs an NVIDIA CUDA device with native BF16 support because the runtime loads the model with bitsandbytes NF4.

```sh
docker compose -f docker-compose.yml --env-file .env.example config --quiet
docker compose -f docker-compose.yml up --build -d
docker compose -f docker-compose.yml ps
docker compose -f docker-compose.yml down
```

The service is intentionally isolated with `network_mode: none` and serves HTTP on its private loopback interface. The healthcheck verifies that endpoint from inside the container.

## Apple Container

Apple hardware cannot execute this release because its runtime requires a native NVIDIA CUDA device with NF4 support. The audited `container` CLI is version 1.0.0, has no registered runtime, and provides no Compose command. Install a patched `container` release at version 1.2.0 or later before using it for image inspection or builds because version 1.0.0 has environment-inheritance and TCP-forwarder advisories.

Use the Linux target explicitly and allow the CLI to select Rosetta automatically. Omit `--rosetta`.

```sh
container build --platform linux/amd64 --tag foster-apertus-8b .
```

The current service exposes no host TCP endpoint. A publish mapping in the form `--publish 127.0.0.1:H:C` cannot make this isolated loopback listener reachable from an Apple host.
