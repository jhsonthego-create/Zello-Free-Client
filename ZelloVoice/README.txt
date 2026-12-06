PUBLIC SOURCE EDITION: follow ../README.md and ../docs/ for installation; the notes below describe the original application behavior. Copy import-development.example.txt to import.txt before following development-mode examples.

Zello Voice Announcer for Windows x64

Extract the entire ZIP to a writable folder. Open PowerShell in the folder with voice.cmd.

Fill in the first four lines of import.txt. Check the MME numbers with .\voice.cmd devices:
username: your Zello username
password: your Zello password
channelname: your channel name
token: your Zello auth token
input:
output:
speakerout:false

In PowerShell, run:
.\voice.cmd --setup --import import.txt
.\voice.cmd run

A complete import reuses device numbers that are available on this PC. If an
imported input or output number is blank or unavailable, setup says so, lists
the local MME choices, and asks you to select one. Device numbers match the
MME-only listing from .\voice.cmd devices. If Windows lists identical MME
names, give the devices distinct, short names in Windows Sound settings.
Previously saved non-MME selections remain usable until you reselect devices.

After device selection, setup validates the imported values, encrypts them with
current-user Windows DPAPI, checks that they decrypt correctly, and replaces
the contents of the imported text file with encrypted data. The active
config.json contains audio settings and an encrypted copy of the account.
Run uses that copy automatically. Perform the import under the Windows account
that will run the program. If setup is interrupted after the input file is
encrypted, rerun the same command. A later setup without --import preserves
the saved account. To rotate credentials, fill in a fresh text file and import it.
Use UTF-8 or Windows PowerShell UTF-16 with BOM. Passwords may contain colons.
One optional space immediately after the password colon is a separator.

.\voice.cmd monitor-test checks the input level locally. Devices must accept
48 kHz audio. If you rename a device or change drivers, rerun setup.

For physical audio choose Line In. For VB-CABLE, select CABLE Input as the
announcement application's playback device and CABLE Output as this program's
recording device.

Set speaker_out to true to hear other Zello channel users through the selected
Windows playback device. For powered speakers on the green jack, choose the
matching Speakers / Line Out device. False (default) keeps the output closed.
The selected input feeds only the outgoing Zello VOX sender in either mode.
Keep playback separate from the recording source, including virtual routing.

monitor-test displays local input levels. To check the speaker, use run and
transmit on the same channel from a second account. Press Ctrl+C to stop before starting run. Without an imported account, run prompts for the account password and
a valid Friends & Family auth token at the masked prompts. For unattended use
the process can read ZELLO_PASSWORD and ZELLO_TOKEN from its environment.
Use a named account with permission to speak in the channel. A sample developer
token expires after 30 days. An issuer private key is not itself an auth token.

VOX opens at -46 dBFS RMS by default. Make vox_dbfs more negative for quieter
sources. preroll_ms (240) retains the beginning of speech. hang_ms (2000) keeps
the stream open during short pauses. Zello may reject rapidly repeated stream
starts with `start_stream: woodpecker prohibited`; the 2000 ms hang time avoids
that rapid start/stop pattern. Changes to config.json apply at next run. Network
outages interrupt delivery; reconnect resumes with current audio.
Ctrl+C exits.

Verification used synthetic audio, simulated capture and speaker callbacks and a local
WebSocket channel. Confirm the physical or virtual routing on your PC and listen
from a second Zello account to check the live path.


PRODUCTION AUTHENTICATION (new)

Use your own HTTPS Zello token server; see the separate ZelloTokenServer
package. Copy import-production.example.txt to production.txt, then fill
username, password, channelname, token_server_url and token_server_api_key.
Leave auth_mode:production. No sample token is required. Input/output may be
blank to prompt for local devices. Never put the issuer or private signing
key on this client.

  .\voice.cmd --setup --import production.txt
  .\voice.cmd run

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
