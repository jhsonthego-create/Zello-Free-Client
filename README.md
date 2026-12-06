# Zello Voice Gateway

**Public source handoff | Windows x64 v7 · Linux x64 v5 · PHP token server v1 (HestiaCP path correction)**

An independent, open-source audio gateway for the publicly documented Zello Friends & Family Channel API. Connect a microphone, radio receiver or virtual audio cable to a channel. The gateway sends audio automatically when it detects sound (VOX); optional playback lets you hear other channel members. No official desktop client or paid Zello Work account is needed for eligible Friends & Family use. This is not an official Zello product, and the source license does not grant permission to use the Zello service outside its terms. Use only channels and audio you are authorized to access and redistribute. Do not use this software as the sole path for emergency communications.

## Start here

You do not need to know Python. You should be comfortable downloading a ZIP, editing a plain text file, opening PowerShell or a Linux terminal, and copying commands. A production token server additionally requires an HTTPS website with PHP and administrative access (or a trusted administrator to set it up). You can run the gateway on a separate computer from the token server.

| What you want | Instructions |
|---|---|
| Run on Windows | [Windows setup](docs/WINDOWS.md) |
| Run on Linux | [Linux setup](docs/LINUX.md) |
| Run without renewing a token every 30 days | [Production token server](docs/TOKEN-SERVER.md) |
| Configure audio, credentials, multiple channels or reboot startup | [Operation guide](docs/OPERATION.md) |
| Ask a normal chat-based AI to help | [LLM and maintainer handoff](docs/HANDOFF.md) |
| Publish, redistribute or modify the project | [Licensing and release checklist](docs/REDISTRIBUTION.md) |

## How it fits together

```text
Your microphone / line input / virtual audio cable
                     |
               Windows or Linux gateway
                     |  authenticated HTTPS POST (production mode only)
                     +------> Your PHP token server
                     |        RSA private key stays here
                     |<------ short-lived signed token
                     |
                     +------> Zello channel via secure WebSocket
                     |<------ incoming audio (optional)
                     v
               Separate playback device
```

Each gateway needs its own authorized Zello username/password and channel selection. An eligible developer account supplies API credentials. In production mode, your server issues short-lived RS256 tokens; the client requests a fresh token for each login. The PHP service does not receive your Zello username, password or audio. You can operate several clients and channels with one token service; give each gateway an independently revocable access key. No shared public token service is provided here.

## Choose an authentication mode

- **Development:** use the sample development token from your own Zello developer account for limited development/testing. It expires after 30 days; it is not intended for production. No PHP server is required for this mode.
- **Production:** use your own issuer/private key on a private HTTPS server. Set up the server first, then configure clients. No manual monthly development token renewal. The signing key never goes into a gateway configuration.

Official references: [developer portal](https://developers.zello.com/), [API specification](https://github.com/zelloptt/zello-channel-api/blob/main/API.md), [authentication](https://github.com/zelloptt/zello-channel-api/blob/main/AUTH.md), [production authentication examples](https://github.com/zelloptt/zello-channel-api/tree/main/auth), [Zello terms](https://zello.com/terms/). Review the current applicable terms and developer access before deployment. Consumer API availability does not mean unlimited or commercial use is authorized.

## Source layout

```text
ZelloVoice/          Windows source, requirements, launcher, install.cmd
ZelloVoice-Linux/    Linux source, requirements, launcher, install.sh
ZelloTokenServer/    PHP signer, Python gateway manager, offline tests
 docs/               Guides, verification and redistribution notes
 LICENSE             MIT for original project code/documentation
 .gitignore          Local credentials, configurations, runtime and caches
```

The complete project source is included, not a request for an AI to recreate it. Third-party binaries are installed on your own computer from upstream packages. In particular, this repository does not redistribute the original Windows runtime containing GPL-associated multimedia libraries. The supplied Windows launcher can also use an existing compatible portable runtime. See the redistribution guide before publishing binaries.

## Current verification

The upstream application baseline was reported working on Windows and Linux (including production login). The server deployment path was corrected to HestiaCP's existing `private/` directory and authenticated issuance was confirmed on a live server. The public package preserves the voice and token-client Python source, corrects the PHP path, adds blank example configurations and installation helpers, and reruns the seven existing offline tests. See [results](docs/OFFLINE-TESTS.txt). Native execution of the new Windows installer, physical audio on an independent target, and startup after reboot still require testing. No live credentials or author-specific network details are shipped.
