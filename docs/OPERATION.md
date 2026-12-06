# Operation and troubleshooting

## Configuration fields

Copy a template rather than editing Python. Use one field per line, a colon between the name and value, no comments or extra fields. Passwords can contain colons. A single space immediately after the password separator is treated as a separator. The production template is:

```text
username:
password:
channelname:
auth_mode:production
token_server_url:https://example.com/token.php
token_server_api_key:
input:
output:
speakerout:false
```

Use your real values privately. For development mode the template contains `token:` instead of the server fields. `auth_mode:development` is optional for development imports. Do not include actual credentials in reports or public repositories. Input/output numbers are only meaningful on the computer where `devices` was run; blank or unavailable numbers prompt for local choices. Output selection may still be requested when playback is disabled. `speakerout:false` is send-only; true enables received channel audio. Use separate physical or virtual routes to prevent feedback. The program ignores incoming audio from the same Zello username; that does not prevent external electrical or acoustic feedback.

## Audio and VOX

| Setting in config.json | Default | Meaning |
|---|---:|---|
| vox_dbfs | -46 | RMS threshold in dBFS; more negative is more sensitive |
| preroll_ms | 240 | Approximate audio retained before opening VOX |
| hang_ms | 2000 | Keep the stream open through brief pauses |

Stop the process before editing these non-secret settings. Preserve the encrypted account field; do not edit it. Valid ranges: -100 to 0 dBFS, 0 to 2000 ms preroll, 20 to 10000 ms hang. The audio path uses 48 kHz mono signed PCM, 20 ms Opus frames; confirm the input/output device supports 48 kHz. `monitor-test` prints peak levels, while the actual VOX threshold uses RMS; they are not identical. Keep the 2-second hang time initially. Short hang settings can lead to `start_stream: woodpecker prohibited` (rapid transmissions rejected by Zello). A virtual cable is not required for physical line-in. With VB-CABLE on Windows, select CABLE Input as the source application's playback device and CABLE Output as this gateway's capture device. Avoid connecting a receiver's speaker-level output directly to a microphone input without appropriate level matching.

## More than one channel

Run one process per channel. One token service can serve multiple authorized users/channels; assign a separate gateway access key per installation. Concurrent sessions with the same Zello username may have service-dependent behavior, so use separate permitted accounts and test them. Use separate configuration files and audio routing. The simplest method for beginners is to copy the source folder before setup, install dependencies in each copy, and use a distinct import and configuration per copy. Advanced users can use `--config PATH` with a new copy of config.example.json in an existing private instance directory; Linux derives the .key filename from that path. Do not share config/key files between instances. Test for audio-device contention.

## Automatic startup

First verify the imported account runs without interactive input and that it reconnects. Linux: `./voice.sh run </dev/null`. Windows: launch `.\voice.cmd run` as the same account used for setup. Neither configured client requires an encryption password. This does not automatically create a startup service. Old or unconfigured accounts may prompt; complete the import before configuring startup.

Windows Task Scheduler: Create Task, name it for the gateway, use the same Windows account as setup. Start at logon initially (audio often requires an interactive session); action Program `cmd.exe`, arguments `/c "C:\Zello-Voice\ZelloVoice\voice.cmd run"`, Start in `C:\Zello-Voice\ZelloVoice` (replace paths). Enable restart on failure, disable unnecessary execution time limit, prevent parallel instances, test the task. Boot-before-logon may need a dedicated account with a loaded profile, appropriate Task Scheduler credentials, and audio devices available in that session. DPAPI is user-bound. Do not assume LocalSystem can decrypt the configuration or use desktop audio.

Linux native systemd example: save as `/etc/systemd/system/zello-voice.service` with actual paths and an existing unprivileged account. Use a user service instead where audio depends on a desktop session.

```ini
[Unit]
Description=Zello Voice gateway
Wants=network-online.target
After=network-online.target

[Service]
Type=simple
User=gatewayuser
WorkingDirectory=/home/gatewayuser/Zello-Voice/ZelloVoice-Linux
ExecStart=/home/gatewayuser/Zello-Voice/ZelloVoice-Linux/voice.sh run
Restart=on-failure
RestartSec=10
UMask=0077

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now zello-voice.service
sudo systemctl status zello-voice.service
sudo journalctl -u zello-voice.service -f
```

With PulseAudio/PipeWire or WSLg, a system service may lack the user's sound session. Prefer a user unit started in the correct session; remove `User=` for a user unit, use `WantedBy=default.target`, and use `systemctl --user`. Boot without login requires testing audio availability; enabling lingering does not create a working audio session by itself. WSL also requires Windows to start the distro. Root can launch the service as the configured user; do not run the gateway as root unnecessarily. Native reboot behavior is not verified by the supplied offline tests.

## Upgrade and recovery

Stop the old process. Back up its config and Linux key securely, and keep the old source. Copy only updated source modules/launchers/templates as appropriate; never overwrite working credentials. Install dependencies into the new directory if needed. For a Windows account or machine change, reimport using a fresh plaintext template. On Linux restore config and its matching key together, or reimport. If the signing server is lost, recover its private files or obtain a new authorized signing identity and reconfigure. If credentials are leaked, rotate/revoke at their respective services; deleting a Git commit is insufficient.

## Acceptance tests before relying on a gateway

- List local capture and playback devices; test input locally and check level.
- Import credentials including blank or invalid numeric device indexes; select the right replacements.
- Verify HTTPS issuance, then production login. Do not treat HTTP 200 alone as Zello acceptance.
- Listen from a second account to a controlled test transmission. Test speech onset, pauses, hang time and playback with speakerout enabled. Check for feedback.
- Disconnect network briefly, restore it, confirm the client reconnects and fresh audio works. The app does not guarantee recovery of audio sent during outages. A login rejection may stop the app rather than retry forever.
- Restart the application and reboot under the intended service account. Confirm no prompt and actual audio flow, not just a running process.
- Test independent gateway keys, revocation and separate instances. Record test results without secrets.
