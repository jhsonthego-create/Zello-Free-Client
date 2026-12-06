PUBLIC SOURCE EDITION: follow ../README.md and ../docs/ for installation; the notes below describe the original application behavior. Copy import-development.example.txt to import.txt before following development-mode examples.

Zello Voice for Ubuntu x86_64

This package uses Python 3 from Ubuntu. It does not install anything system-wide.
The Windows package remains separate.

1. Install dependencies (Ubuntu/Debian):

   sudo apt update
   sudo apt install python3 python3-venv python3-pip libportaudio2 libasound2-plugins

   pulseaudio-utils is optional; install it if you want the pactl diagnostic command.

2. Extract this folder to a writable location.

3. From this folder:

   ./install.sh
   ./voice.sh devices

4. Fill import.txt with your Zello credentials and the input/output device
   numbers shown by devices. Device numbers from another PC may not match. If an
   imported input or output number is blank or unavailable, setup says so,
   lists the devices on this PC, and asks you to choose one. Leave
   speakerout:false to keep channel playback off, or set true to play received
   Zello audio through the selected output. The import file is preserved as
   readable text.

5. Import and protect the account:

   ./voice.sh --setup --import import.txt

   Setup encrypts the imported account into config.json with a random local key
   saved as config.key. The key file is restricted to your Linux user, so run
   needs no password and can start unattended after a reboot. Keep config.json
   and config.key together and protected; anyone who can access both can unlock
   the account. Device choices are saved by host API and device name, rather
   than relying on numbers at run time. If a saved device is renamed or removed,
   rerun setup.

6. Start the sender:

   ./voice.sh run

   To check capture levels locally without connecting to Zello:

   ./voice.sh monitor-test

The sender captures the selected mono input and uses VOX to send Opus audio.
speakerout controls playback of other channel users to the selected output.
Incoming channel audio is never transmitted back through this program.

VOX opens at -46 dBFS RMS by default. The default hang_ms is 2000 ms to avoid
splitting voice at short pauses. Zello may reject rapidly repeated stream starts
with `start_stream: woodpecker prohibited`; the hang time avoids that rapid
start/stop pattern. Adjust vox_dbfs, preroll_ms, and hang_ms in config.json as
needed.

Audio devices must support 48 kHz mono input and 48 kHz output. PortAudio must
see the sound devices. On Ubuntu, check that the account has access to the
audio session and that PortAudio sees ALSA or PulseAudio/PipeWire devices.

Credentials are encrypted with AES-256-GCM. Keep import.txt private until
setup, then remove it yourself if you no longer need the plaintext copy.


PRODUCTION AUTHENTICATION (new)

Use your own HTTPS Zello token server; see the separate ZelloTokenServer
package. Copy import-production.example.txt to production.txt, then fill
username, password, channelname, token_server_url and token_server_api_key.
Leave auth_mode:production. No sample token is required. Input/output may be
blank to prompt for local devices. Never put the issuer or private signing
key on this client.

  ./voice.sh --setup --import production.txt
  ./voice.sh run

The existing encrypted account storage protects the gateway access key as
well as the Zello password. Windows encrypts the imported file in place;
Linux leaves the import file readable, so restrict it and remove it securely
when no longer needed. A fresh token is fetched before each connection.
TLS certificates are verified and redirects rejected. Token server failure
retries automatically; no encryption password is needed at startup.
Existing development imports still work, without auth_mode or with
auth_mode:development. To change auth modes, import a fresh text file.
Use the same OS account as setup for unattended startup.
When upgrading, stop the application, back up config.json (and Linux
config.key), and copy only voice.py and token_client.py into the existing
folder, plus the new example and README. Do not overwrite live configs.
Test the token server and audio on the target OS before relying on it.
