# Maintainer and LLM handoff

This document accompanies actual source code for Windows v7, Linux v5 and PHP server v1. It is not a reconstruction specification. A normal conversational AI can inspect the small source files and guide a non-programmer. No AI coding agent is required; use your own computer for installation, builds and live tests.

## Instructions for the receiving AI

Read README.md and the platform guide first. Inspect the actual source before suggesting a change. Preserve the working protocol, both authentication modes, audio capture and optional playback, VOX, per-platform credential storage, import prompts, reconnect behavior and independent gateway keys. Use the official API references below. Give one clear OS-specific sequence of commands, explain where to run each, and state expected output. Ask for sanitized error output, not account passwords, tokens, private PEMs, issuer values, live configuration files or encryption keys. Do not claim to have run native or live tests unless you actually did. Do not replace the application with an unrelated library or rewrite the audio path to resolve a missing Python dependency.

## Source map

| Path | Responsibility |
|---|---|
| ZelloVoice/voice.py | Windows MME device enumeration, DPAPI, setup/import, 48 kHz audio, VOX and Zello WebSocket session |
| ZelloVoice-Linux/voice.py | ALSA/PortAudio enumeration, local AES-GCM key, same audio/VOX and protocol |
| Both token_client.py files | HTTPS POST bearer authentication, validate modes, fetch token, reject redirects and invalid/oversized responses |
| ZelloTokenServer/token.php | PHP 8.1+ HTTPS endpoint, auth verification, IP restriction, persistent rate window, RS256 signing |
| ZelloTokenServer/manage.py | POSIX file-locking, atomic JSON update, per-gateway key generation/rotation/revocation |
| ZelloTokenServer/tests/test_production.py | Offline server and client tests with temporary synthetic keys and mocked audio modules |
| requirements.txt and launch/install scripts | Local dependencies and operating system entry points |

Both voice.py files are preserved byte for byte from the working archives. Token-client files are identical to the originals. PHP changed only the private path/comment to match HestiaCP; the test fixture follows that layout. Public packaging introduces a Windows venv installer and launcher fallback, initializes fresh config from templates on both systems, and adds documentation. Existing runtime support is retained. No token format or audio protocol changes were made.

## Protocol and implementation facts

Official sources: https://github.com/zelloptt/zello-channel-api/blob/main/API.md ; https://github.com/zelloptt/zello-channel-api/blob/main/AUTH.md ; https://github.com/zelloptt/zello-channel-api/tree/main/auth . Consult these when changing the transport. No reverse engineering of the Zello desktop client is necessary to use this API.

The client connects to `wss://zello.io/ws`, sends JSON logon with username, password, auth_token and channels, and waits for the channel online event. Stream commands include start_stream/stop_stream; stream IDs are assigned by the server. Current codec settings: 48,000 Hz, mono, 20 ms frames (960 samples), Opus; codec header is Base64 of little-endian uint16 sample rate, uint8 frames-per-packet (1), uint8 frame duration (20). Binary audio uses type byte 1, big-endian uint32 stream ID and uint32 packet ID, then encoded audio. Keep the existing encoder and decoder implementation as the source of truth. The code uses `av.CodecContext.create('libopus','w')`. See `packet()` for exact packet behavior. Monitor-test is local; it does not log into Zello.

Production token service: authenticated HTTPS POST with empty body and `Authorization: Bearer NAME.HEXSECRET`; success JSON has `auth_token` and `expires_at`. The JWT has RS256 header, issuer and Unix expiration claims, Base64URL encoding without padding. Default TTL 3600 s, local range 60–86400 s. Issuance rate limit 10 per rolling 60 s per key. The PHP service hashes gateway secrets in clients.json; state is locked for rate checks. Gateway access keys are not scoped to a specific Zello username/channel. The client validates HTTPS, refuses redirects, fetches a new token for each connection, retries token provisioning failures with 5–60 s backoff, and retries connection interruptions after 5 s. Some Zello protocol/login rejections exit; diagnose the actual error. No signing key goes to a client. No requirement to use a legacy Base64 workaround.

## Offline regression procedure

From the repository root on Linux with Python 3, venv and PHP CLI/OpenSSL installed:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install cryptography numpy websockets
php -l ZelloTokenServer/token.php
.venv/bin/python ZelloTokenServer/tests/test_production.py
```

Seven tests cover development-token handling, HTTPS validation, token requests, error handling, redirects, platform import validation (including Linux encryption), and PHP response codes, signature, claims, rate limiting and key management. They use generated test keys, not Zello credentials. The current suite does not establish native DPAPI, actual playback, user-specific setup, unattended reboot, real TLS reverse proxy deployment or live service compatibility. Perform the live checklist in OPERATION.md before declaring any changed build ready.

## Original release references

The source was extracted from the three named working release archives. The public tree keeps them separate for traceability and includes no runtime binaries, original archives, operational configuration, identifying server details or personal information. See REDISTRIBUTION.md and OFFLINE-TESTS.txt for publication and verification boundaries.
