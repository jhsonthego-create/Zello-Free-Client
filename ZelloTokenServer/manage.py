#!/usr/bin/env python3
"""Run as the Hestia web domain owner, never from public_html."""
import argparse, hashlib, ipaddress, json, os, re, secrets, tempfile
from pathlib import Path
import fcntl

def save(path, data):
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f:
            json.dump(data,f,indent=2); f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name): os.unlink(name)

def main():
    p=argparse.ArgumentParser(); p.add_argument('action', choices=['add','rotate','revoke','list']); p.add_argument('name',nargs='?'); p.add_argument('--ip',action='append',default=[]); p.add_argument('--directory',type=Path,default=Path(__file__).resolve().parent)
    a=p.parse_args(); d=a.directory.resolve(); os.umask(0o077)
    if a.action!='list' and not re.fullmatch(r'[A-Za-z0-9_-]{1,48}',a.name or ''): p.error('Gateway name required (letters, numbers, _ or -).')
    ips=[str(ipaddress.ip_address(x)) for x in a.ip]
    with (d/'manage.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX); path=d/'clients.json'; c=json.loads(path.read_text()) if path.exists() else {}
        if a.action=='list':
            for n,v in c.items(): print(n, 'enabled' if v['enabled'] else 'revoked', ', '.join(v.get('ips',[])) or 'any IP')
            return
        if a.action=='add' and a.name in c: p.error('Already exists; use rotate.')
        if a.action!='add' and a.name not in c: p.error('Unknown gateway.')
        if a.action=='revoke': c[a.name]['enabled']=False; save(path,c); print('Revoked; already issued JWTs may remain valid until expiration.'); return
        secret=secrets.token_hex(32); c[a.name]={'enabled':True,'sha256':hashlib.sha256(secret.encode()).hexdigest(),'ips':ips or c.get(a.name,{}).get('ips',[])}; save(path,c)
        print('Save privately; shown once: '+a.name+'.'+secret)
if __name__=='__main__': main()
