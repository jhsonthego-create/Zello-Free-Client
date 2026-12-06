# Linux x64: install and run

These commands target Debian/Ubuntu x86_64. Other distributions need their equivalents for Python, PortAudio and ALSA/PulseAudio. WSL may work with a suitable WSLg/audio session; native headless audio and Raspberry Pi are not verified by this release.

## 1. Prepare dependencies

In a terminal:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip libportaudio2 libasound2-plugins
```

Optional diagnostics: `sudo apt install alsa-utils pulseaudio-utils`. Use the native Linux filesystem for the application and credentials, especially with WSL; Windows-mounted drives may not enforce chmod as expected. Download and extract the repository ZIP and change into its `ZelloVoice-Linux` folder (adapt this example to the actual extraction path):

```bash
cd ~/Zello-Voice/ZelloVoice-Linux
chmod +x install.sh voice.sh
./install.sh
./voice.sh devices
```

The installer creates a local `.venv`, initializes config.json if absent, and installs the Python packages in requirements.txt. It does not require changing system Python. PyAV wheels normally include the multimedia libraries, including Opus; if pip cannot find a compatible wheel, inspect the output before attempting a source build. Do not install arbitrary third-party binaries. A missing `av` module usually means this directory has not been installed yet.

## 2. Import and run

For production, first set up your token server. Use a private file and text editor:

```bash
umask 077
cp import-production.example.txt production.txt
chmod 600 production.txt
nano production.txt
./voice.sh --setup --import production.txt
./voice.sh monitor-test
```

For development testing instead, use import-development.example.txt copied to development.txt. Ctrl+C stops monitor-test. Then:

```bash
./voice.sh run
```

Expect `Ready on YOUR_CHANNEL. Press Ctrl+C to stop.` Setup stores the account encrypted in config.json and creates a 32-byte local key (config.key). Keep both together, owned by the user who will run the app. No encryption passphrase is needed after setup. The plaintext import file is NOT automatically removed or encrypted on Linux; after successful import, delete it if not needed, or move it into secure storage. Deleting a file does not guarantee erasure from SSDs, snapshots or backups.

## 3. Check common failures

```bash
./voice.sh devices
.venv/bin/python -m pip check
ls -l config.json config.key
```

If audio is unavailable, use `arecord -l`, `aplay -l`, `pactl info` and `pactl list short sources` if installed. Ensure the same user and sound session can access the audio devices. Rerun setup after renaming/removing devices. Avoid running as root just to get sound. If the token server is unavailable the client retries automatically; see the server guide for HTTP codes. If logon is rejected verify the Zello account and channel permissions first.

For automatic startup and multi-instance operation, follow [OPERATION.md](OPERATION.md). The launcher may fall back to system Python if .venv is missing; run install.sh instead of trying to install packages globally.
