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
SCANNER_MAX_CONCURRENT_SCANS=2
TRADE_CLAMAV_TIMEOUT_SECONDS=30
```

Then run:

```sh
docker compose -f docker-compose.scanner.yml up -d --build
```

Caddy terminates TLS. The gateway is not directly published, and clamd is reachable only on the internal Docker network.

## Upload handling and resource bounds

- The gateway requires a bearer token for scan requests.
- The default maximum upload size is 25 MiB; configure it with `SCANNER_MAX_SCAN_BYTES`.
- The default concurrency limit is two simultaneous scans; configure it with `SCANNER_MAX_CONCURRENT_SCANS`.
- Each accepted request is buffered in a bounded `SpooledTemporaryFile`. The handler rejects a chunk that would exceed the maximum before writing that chunk, so accepted content does not roll over to disk.
- The semaphore bounds the number of in-memory request buffers held for active scans. Requests waiting for a scan slot are not read into an application buffer.
- Uploaded content is not written to durable storage or logged. The gateway does not retain scan submissions after the request completes.

These controls bound application-side buffering, not total process memory. Allow additional memory for Python, TLS, request overhead, ClamAV, and the operating system. Monitor memory and tune concurrency/size limits conservatively for the selected host.

## Render configuration — only after deployment and verification

Set these secrets on the Render API service only after the scanner is live:

- TRADE_CLAMAV_URL=https://scanner.example.org
- TRADE_CLAMAV_TOKEN=<same secret as SCANNER_GATEWAY_TOKEN>

The application adapter requires HTTPS and bearer authentication. Do not configure these values before the gateway is verified.

## Verification gates

1. Health endpoint responds over valid TLS.
2. Readiness endpoint returns ready only when clamd answers PING.
3. Unauthenticated scan request returns 401.
4. Authenticated clean test content returns CLEAN.
5. Standard EICAR test string returns INFECTED.
6. Oversized input returns 413, including requests without a trustworthy Content-Length.
7. Stopping clamd results in UNAVAILABLE, never CLEAN.
8. No public listener exists on TCP 3310.
9. Only after these checks, configure Render secrets and test the adapter.
10. Keep application ingestion disabled until all other readiness gates pass.

Use disposable test content and EICAR only; never test with real exporter documents.
