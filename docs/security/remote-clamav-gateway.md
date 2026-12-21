# Remote ClamAV scanner gateway

This service is deployed separately from Render. The HTTPS gateway relays content to clamd over a private Docker network; the clamd TCP port is never published.

## Host requirements

- Linux VM with at least 4 GiB RAM available to ClamAV.
- DNS A/AAAA record pointing to the VM.
- Inbound TCP 80 and 443 for Caddy HTTPS certificate issuance.
- SSH restricted to trusted administrator addresses.
- Docker Engine and Docker Compose plugin.
- A cryptographically random gateway token of at least 32 characters, stored only on the VM and in the Render secret store.

## Configure and start

Create a private .env file on the VM (never commit it):

```dotenv
SCANNER_DOMAIN=scanner.example.org
SCANNER_GATEWAY_TOKEN=replace-with-a-long-random-secret
SCANNER_MAX_SCAN_BYTES=26214400
TRADE_CLAMAV_TIMEOUT_SECONDS=30
```

Then run:

```sh
docker compose -f docker-compose.scanner.yml up -d --build
```

Caddy terminates TLS. The gateway is not directly published, and clamd is reachable only on the internal Docker network. The gateway uses an anonymous temporary file while scanning; uploaded documents are not written to durable storage or logged.

## Render configuration — only after deployment and verification

Set these secrets on the Render API service only after the scanner is live:

- TRADE_CLAMAV_URL=https://scanner.example.org
- TRADE_CLAMAV_TOKEN=<same secret as SCANNER_GATEWAY_TOKEN>

The application adapter requires HTTPS and bearer authentication. Do not configure these values before the gateway is verified.

## Verification gates

1. Health endpoint responds over valid TLS.
2. Unauthenticated scan request returns 401.
3. Authenticated clean test content returns CLEAN.
4. Standard EICAR test string returns INFECTED.
5. Oversized input returns 413.
6. Stopping clamd results in UNAVAILABLE, never CLEAN.
7. No public listener exists on TCP 3310.
8. Only after these checks, configure Render secrets and test the adapter.
9. Keep application ingestion disabled until all other readiness gates pass.

Use disposable test content and EICAR only; never test with real exporter documents.
