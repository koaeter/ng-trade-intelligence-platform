# Pass 214 — Correct ClamAV protocol framing and live-daemon test

## Finding

Review of the Pass 213 adapter found that the INSTREAM command and response handling used escaped backslash-zero text rather than actual NUL bytes. The protocol-level fake mirrored that framing, so the original unit test did not expose the defect.

## Changes

- Send the clamd command as a NUL-terminated `zINSTREAM` command.
- Remove actual NUL terminators from the daemon response before classifying CLEAN, FOUND, or ERROR.
- Update the fake-daemon tests to use actual NUL bytes and assert the wire command terminator.
- Add a live-daemon integration test that checks clean content and the standard EICAR antivirus test signature.
- Add a ClamAV service to the regular CI job and wait for its PING/PONG readiness response.
- Include the live integration test and NAFDAC validation runner in the Ruff gate.

## Security boundary

The scanner remains fail-closed. An unavailable daemon, malformed response, infected content, or scan error does not permit artifact storage. The integration test uses the EICAR test signature, not a live malware sample.

## Validation

The corrected protocol and live-daemon integration completed successfully in CI run [48531847680](https://github.com/koaeter/ng-trade-intelligence-platform/actions/runs/48531847680), on commit `d17db13e14f9fd01dd600502c03cd55111728463`. The run confirmed the daemon readiness handshake, clean-content acceptance, EICAR detection, and the complete backend suite (**456 passed, 1 skipped**).
