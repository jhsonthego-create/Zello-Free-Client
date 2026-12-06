# Windows x64: install and run

## 1. Download and extract

Download the repository ZIP from GitHub (Code > Download ZIP), right-click it, choose Extract All, and move the extracted folder to a user-writable, private location. Avoid Program Files and cloud-synced folders. Open the `ZelloVoice` subfolder in File Explorer, click the address bar, type `powershell` and press Enter. All commands below are for that PowerShell window unless noted.

## 2. Install Python and dependencies (one time)

The source release has no bundled Python executable. Download an official **64-bit Python 3.12** Windows installer from https://www.python.org/downloads/windows/ and install it with pip and the Python launcher (`py`). Use an official maintained version compatible with the required wheels. Verify:

```powershell
py -3.12 --version
py -3.12 -c "import struct; print(struct.calcsize('P')*8)"
```

Expect `64` on the second line. Run:

```powershell
.\install.cmd
.\voice.cmd devices
```

The installer creates `.venv`, installs packages from PyPI without compiling native code, initializes config.json from the safe template if missing, checks dependencies and checks for the Opus encoder. No administrator rights or activation of the environment should be needed. Python remains installed on the computer. You do not need a separate opus.dll download when compatible PyAV wheels supply the needed libraries. If binary wheels are unavailable, stop and inspect the pip error; do not download DLLs from random websites.

For portable Python distributions, see [REDISTRIBUTION.md](REDISTRIBUTION.md). The launcher prefers a compatible `runtime\python.exe` if present, otherwise uses `.venv\Scripts\python.exe`. Do not mix architectures or add an untrusted runtime directory.

## 3. Choose credentials and audio devices

For production, complete [TOKEN-SERVER.md](TOKEN-SERVER.md) first. Copy the example and edit it locally:

```powershell
Copy-Item .\import-production.example.txt .\production.txt
notepad .\production.txt
```

Fill all required values. Leave input and output blank to select from the local devices. Set speakerout:true to hear channel audio. Do not share the populated file. For development testing instead, copy `import-development.example.txt` to `development.txt` and fill its sample token and account fields.

```powershell
.\voice.cmd --setup --import production.txt
.\voice.cmd monitor-test
```

For development, substitute development.txt. Windows setup uses the MME device list; input/output indexes are local to the PC. The import file is replaced with encrypted data after successful import. Do not edit that encrypted file as plaintext; use a fresh copy of the example to change credentials. The current Windows account protects the data using DPAPI. Run as the same Windows account used during setup.

Speak or send known audio to the input; monitor-test prints local peak dBFS. Ctrl+C stops monitoring. Start normal operation:

```powershell
.\voice.cmd run
```

Expected after successful login and channel readiness: `Ready on YOUR_CHANNEL. Press Ctrl+C to stop.` Test sending and optional playback with a second authorized account. See [OPERATION.md](OPERATION.md) for VOX, virtual cables and startup.

## 4. Troubleshoot

| Message | Next step |
|---|---|
| py not found | Install official Python and launcher, reopen PowerShell. |
| No module named av | Run install.cmd in this folder; do not use another Python installation. |
| No matching distribution | Verify Python is x64 3.12; check supported wheel versions. |
| Device unavailable | Run devices and reimport with input/output blank. |
| logon: invalid password | Confirm Zello account credentials and permissions. |
| Token server returned HTTP 401/503 | Follow server troubleshooting, not audio-driver changes. |
| DPAPI decryption error | Use the original Windows account/profile or import fresh credentials. |

A different Windows account or computer may not be able to decrypt your protected config. Back up securely, but be prepared to reimport. See operation guide for automatic startup and upgrade instructions.
