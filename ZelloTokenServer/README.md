# Zello production token server (PHP 8.1+)

For authorized Zello Friends & Family development/production integrations, subject to Zello service terms. Source: https://github.com/zelloptt/zello-channel-api/tree/main/auth and https://github.com/zelloptt/zello-channel-api/blob/main/AUTH.md . RS256, issuer and Unix expiration. The private key remains on the server. Do not use the development token for production.

## HestiaCP installation

Create a dedicated HTTPS web domain in HestiaCP and enable a valid certificate and HTTPS redirect. Use a domain with PHP-FPM enabled, PHP 8.1 or newer with OpenSSL, and Python 3 for management. Run the following as the domain owner, not root (replace DOMAIN and USER):

```sh
cd /home/USER/web/DOMAIN
mkdir -p private
mkdir -m 700 private/zello-private
```

Copy `token.php` to `public_html/token.php`. Copy `manage.py` and `settings.example.json` to `private/zello-private/` (not the public directory). In `private/zello-private`, run:

```sh
umask 077
cp settings.example.json settings.json
nano settings.json
nano private.pem
chmod 600 settings.json private.pem manage.py
openssl pkey -in private.pem -check -noout
python3 manage.py add gateway1
```

In settings.json replace the issuer placeholder with the exact issuer from https://developers.zello.com/ → Keys → Add Key. Paste the complete private key PEM from that same key into private.pem, preserving newlines. Do not generate an unrelated RSA key. The key must be usable noninteractively by PHP; protect its directory and backups. The server defaults to 3600-second tokens (allowed local settings 60–86400 seconds). Keep server clocks synchronized. The gateway key printed by manage.py is shown once; save privately. Never paste it into an AI chat or public forum.

Confirm the PHP-FPM worker runs as the domain owner and that its open_basedir permits access to the private/zello-private directory; do not disable the restriction globally. Ensure the web server passes Authorization to PHP and HTTPS is set by the trusted web-server configuration, not an untrusted client header. Do not expose or alias private/zello-private to the web. For NGINX proxy setups, ensure REMOTE_ADDR reflects the actual client if using IP allowlists. Verify the TLS certificate. Use web-server request throttling for unauthenticated traffic as needed; application issuance limit is 10 per rolling 60 seconds per authorized gateway. Disable request-header/body logging of Authorization and response bodies. No token is logged by this application.

A GET request to the HTTPS endpoint should return 405; a POST without Authorization should return 401. To test authorized issuance without placing the secret in shell history or process arguments, run this interactive Python command (it prints the expiration only):

```sh
python3 - <<'PY'
import getpass, json, urllib.request
url=input('HTTPS token URL: ')
assert url.startswith('https://')
key=getpass.getpass('Gateway key: ')
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*a,**kw): return None
r=urllib.request.Request(url,data=b'',headers={'Authorization':'Bearer '+key},method='POST')
with urllib.request.build_opener(NoRedirect()).open(r,timeout=12) as f:
    print('Token issued; expiration:',json.load(f)['expires_at'])
PY
```

Management commands (from private directory):

```sh
python3 manage.py list
python3 manage.py add gateway2 --ip 192.0.2.10
python3 manage.py rotate gateway1
python3 manage.py revoke gateway2
```

IP restriction is optional, exact address only; rotation retains existing IP restrictions unless replacement addresses are provided. Revocation stops future issuance; JWTs already issued may remain valid until expiry and existing Zello sessions may persist. A compromised Zello signing key requires revocation/rotation at Zello's developer portal. Back up the private files securely; no public ZIP should contain these files.

## Gateway setup

Use the updated Windows or Linux package. Copy `import-production.example.txt` to a private `production.txt`, fill the Zello account, channel, HTTPS URL and gateway key. Do not enter issuer/private key in the client. Run the normal setup/import and then run. See each platform's README. Development-mode imports remain supported. The gateway retrieves a fresh JWT at each login; there is no need to reconnect just because the JWT expires while already connected. Token provisioning errors retry with exponential delay (5–60 seconds). A Zello login rejection still requires troubleshooting and follows the original application's error behavior.

## Testing limits

Offline tests verify signature/claims, HTTP status logic in a PHP CLI request harness, revocation, rate limit and Python response/error behavior. They do not establish public HTTPS configuration, actual Zello acceptance, or native audio operation. Test those before deployment. PHP does not receive Zello passwords or audio. The endpoint contract is a local implementation choice, not a Zello API requirement.

To repeat offline tests, extract all three archives into the same parent folder (so ZelloTokenServer, ZelloVoice and ZelloVoice-Linux are siblings). With PHP CLI and a Python virtual environment containing cryptography, numpy and websockets, run `python ZelloTokenServer/tests/test_production.py`. Audio modules are mocked for the configuration tests; native Windows DPAPI and actual audio are not tested by this suite.
