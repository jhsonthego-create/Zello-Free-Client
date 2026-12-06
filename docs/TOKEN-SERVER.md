# Production token server: beginner-friendly deployment

## What you need

A Zello developer account with authorized Friends & Family API credentials; a Linux web host with PHP 8.1+ and OpenSSL, Python 3, and a real HTTPS certificate; and access to administer the site. A domain name or subdomain you control is required for a normal public HTTPS deployment. Example names in this document are placeholders, not a hosted service. Never put your signing key in the client or give it to a public AI service.

1. Sign into https://developers.zello.com/ and open Keys. Select Add Key if needed. Save the exact **Issuer** and complete **Private Key** issued by Zello from the same key record. The sample token is only for development; do not paste it into private.pem. Do not generate a random replacement RSA key unless Zello's own instructions specifically call for it.
2. In HestiaCP add an HTTPS web domain (or use an existing one), enable PHP-FPM, and enable Let's Encrypt and HTTPS redirection. Point your DNS record at your server. Confirm the certificate is trusted. PHP must have OpenSSL enabled.
3. Upload/extract the repository on the server, outside the document root, using SFTP or your hosting file manager. Do not upload the entire repository into public_html. Only token.php belongs in the document root.

## HestiaCP installation

The updated PHP script expects the protected directory at `private/zello-private`, a sibling of `public_html` under `private/`. This matches HestiaCP's default allowed PHP paths. It avoids changing `open_basedir` globally. Run the following as root after replacing the first three example values with the actual site owner, domain and path to the extracted server source. The script refuses to overwrite an existing endpoint or settings.

```bash
(
set -e
set +x
WEBUSER=siteuser
DOMAIN=example.com
SRC=/root/Zello-Voice/ZelloTokenServer
BASE="/home/$WEBUSER/web/$DOMAIN"
GROUP=$(id -gn "$WEBUSER")
PRIV="$BASE/private/zello-private"
test -d "$BASE/public_html"
test -d "$BASE/private"
test -f "$SRC/token.php"
test -f "$SRC/manage.py"
test -f "$SRC/settings.example.json"
test ! -e "$BASE/public_html/token.php"
test ! -e "$PRIV"
php -l "$SRC/token.php"
install -d -m 700 -o "$WEBUSER" -g "$GROUP" "$PRIV"
install -m 600 -o "$WEBUSER" -g "$GROUP" "$SRC/manage.py" "$PRIV/manage.py"
install -m 600 -o "$WEBUSER" -g "$GROUP" "$SRC/settings.example.json" "$PRIV/settings.json"
install -m 644 -o "$WEBUSER" -g "$GROUP" "$SRC/token.php" "$BASE/public_html/token.php"
printf 'Private directory: %s\n' "$PRIV"
)
```

If a test fails, check paths and existing installation. Do not overwrite live credentials. Replace `siteuser` and `example.com` again in the following block, then configure as the site owner (a root administrator may use `sudo -u siteuser`):

```bash
cd /home/siteuser/web/example.com/private/zello-private
sudo -u siteuser nano settings.json
sudo -u siteuser sh -c 'umask 077; nano private.pem'
sudo -u siteuser chmod 600 settings.json private.pem
sudo -u siteuser openssl pkey -in private.pem -check -noout
sudo -u siteuser python3 manage.py add gateway1
```

Set settings.json to the following structure using your actual issuer. Keep the quotes and valid JSON syntax.

```json
{"issuer":"YOUR_ZELLO_ISSUER","ttl_seconds":3600}
```

Paste the entire PEM into private.pem, including the BEGIN and END lines. Use an unencrypted PEM accessible only to the PHP service account; unattended signing requires no interactive password. The RSA check should report `Key is valid`. Save the generated gateway key privately; it is printed only once. It has a name prefix followed by a dot and 64 hexadecimal characters. It is NOT your Zello password or issuer private key.

On a different web stack, deploy only token.php to the public root, ensure the private path resolved by the script is outside that root, and configure PHP filesystem permissions and trusted HTTPS handling appropriately. Never place keys in public_html, create public aliases or turn off certificate verification. Verify HTTP authorization reaches PHP. If behind a reverse proxy, configure trusted client IP handling before using IP restrictions.

## Verify the service before connecting to Zello

Run from a client computer, replacing the example URL:

```bash
curl -i https://example.com/token.php
curl -i -X POST https://example.com/token.php
```

Expected 405 and 401 respectively. Then run the following on a computer with Python 3, in a Linux shell (on Windows save the Python body to a .py file and run with `py -3.12`):

```bash
python3 - <<'PY'
import getpass, json, urllib.request, urllib.error, datetime
url = input('HTTPS token URL: ').strip()
if not url.startswith('https://'):
    raise SystemExit('HTTPS required')
key = getpass.getpass('Gateway API key: ')
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs): return None
req = urllib.request.Request(url, data=b'', method='POST', headers={'Authorization':'Bearer '+key})
try:
    with urllib.request.build_opener(NoRedirect()).open(req,timeout=12) as response:
        obj = json.load(response)
        print('HTTP status:',response.status)
        print('Token length:',len(obj['auth_token']))
        print('Expires:',datetime.datetime.fromtimestamp(obj['expires_at']).astimezone())
except urllib.error.HTTPError as exc:
    print('HTTP error:',exc.code)
PY
```

Paste the key at the invisible prompt (not into the script). A 200 means the server issued a token, not that Zello has accepted it. Now configure the gateway using the production template; a Ready message after production login verifies that stage.

| HTTP code / error | Meaning and action |
|---|---|
| 405 | GET is deliberately rejected. Use POST. |
| 401 | Missing, invalid or revoked gateway key. Check the full prefix and secret. |
| 403 | HTTPS not recognized or restricted client IP. Check trusted proxy configuration. |
| 429 | Too many requests (10 per 60 seconds per key); wait and investigate repeated reconnects. |
| 503 | Server error. Check PHP logs, private directory, settings JSON, key and file ownership. |
| Zello not authorized | If issuance succeeds, verify developer issuer/key pair, account permissions, clock and token acceptance. |

For HestiaCP 503 errors check `/var/log/apache2/domains/DOMAIN.error.log` (if Apache is used) and the corresponding PHP-FPM log. An `open_basedir` warning means PHP cannot read the selected path; keep the private files under the existing allowed `private/` directory. Use `sudo -u siteuser openssl pkey -in private.pem -check -noout` to test permissions. Do not print settings, JWTs, passwords or private keys in tickets.

## Manage multiple gateways

From the private directory, as the site owner:

```bash
python3 manage.py list
python3 manage.py add gateway2
python3 manage.py add fixedsite --ip 192.0.2.10
python3 manage.py rotate gateway2
python3 manage.py revoke fixedsite
```

192.0.2.10 is a documentation address; replace it with the real source address if IP restrictions are desired. An unrestricted key works from any IP. Use a separate key for each installation even though one key can technically be shared. Keys authorize issuance, not particular Zello accounts/channels; the Zello account login and channel membership are separate. Revocation stops future issuance but does not invalidate already-issued tokens or necessarily end existing sessions. Rotating a revoked key re-enables it. Rotation retains previous IP restrictions unless new ones are specified. A compromised signing key must be handled at the Zello developer portal. Keep clocks synchronized.

## Back up privately

Protect `private.pem`, `settings.json`, `clients.json`, `manage.py` and active public `token.php`. Keep an encrypted offsite backup with restricted access. Stop issuance/management briefly or take a consistent snapshot before backup. `manage.lock` and `rate-*.json` are operational state, not signing credentials. Do not publish backup archives or any live configuration. A token server outage interrupts new logins, so plan monitoring and recovery appropriate to your use.

The current implementation uses standard JWT Base64URL, RS256, issuer and expiration. A legacy encoding workaround has been discussed in https://github.com/zelloptt/zello-channel-api/issues/91; do not switch encoding just because of an old issue. Standard encoding worked in the original live production test. No compatibility fallback has been added.
