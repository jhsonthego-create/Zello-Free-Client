"""Production token provisioning; no private signing key on the gateway."""
import json, ssl, time, urllib.request, urllib.error
from urllib.parse import urlsplit

AUTH_FIELDS = ('auth_mode', 'token_server_url', 'token_server_api_key')
class TokenError(ConnectionError): pass

def validate_auth(account):
    mode=account.get('auth_mode','development').lower()
    if mode not in ('development','production'): raise ValueError('auth_mode must be development or production.')
    if mode=='development':
        if not isinstance(account.get('token'),str) or not account['token'].strip(): raise ValueError('Missing development token.')
    else:
        url=account.get('token_server_url',''); u=urlsplit(url)
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.fragment or u.query: raise ValueError('Production token server must be a plain HTTPS URL with no credentials, query or fragment.')
        import re
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}\.[a-f0-9]{64}',account.get('token_server_api_key','')): raise ValueError('Invalid token server API key format.')
    return account

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

def obtain_token(account):
    validate_auth(account)
    if account.get('auth_mode','development').lower()=='development': return account['token']
    request=urllib.request.Request(account['token_server_url'],data=b'',method='POST',headers={'Authorization':'Bearer '+account['token_server_api_key'],'Accept':'application/json','Cache-Control':'no-store'})
    opener=urllib.request.build_opener(NoRedirect(),urllib.request.HTTPSHandler(context=ssl.create_default_context()))
    try:
        with opener.open(request,timeout=12) as reply:
            raw=reply.read(16385)
        if len(raw)>16384: raise ValueError('Oversized response')
        obj=json.loads(raw); token=obj['auth_token']; expiry=obj['expires_at']
        if not isinstance(token,str) or token.count('.')!=2 or not isinstance(expiry,int) or expiry<=time.time()+10: raise ValueError('Invalid token response')
        return token
    except urllib.error.HTTPError as exc: raise TokenError(f'Token server returned HTTP {exc.code}.') from None
    except (OSError,ValueError,KeyError,TypeError): raise TokenError('Token server unavailable or invalid response.') from None
