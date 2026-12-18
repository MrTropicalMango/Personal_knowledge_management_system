"""Read-only Zotero connection check; credentials configured via Keychain Access."""
import argparse, subprocess
from inventory import get
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['test'])
    p.add_argument('--user',required=True)
    a=p.parse_args()
    if not a.user.isascii() or not a.user.isdigit(): p.error('Numeric user ID required')
    try:
        token=subprocess.run(['/usr/bin/security','find-generic-password','-s','PKM-Zotero-Integration','-a',a.user,'-w'],capture_output=True,text=True,check=True).stdout.strip()
        if not token: raise ValueError('Empty token')
        headers={'Zotero-API-Key':token,'Zotero-API-Version':'3','Accept':'application/json'}
        base='https://api.zotero.org/users/'+a.user
        counts=[int(get(base+path+'?limit=1',headers)[1]['Total-Results']) for path in ('/items/top','/collections')]
        print('Conexión Zotero: OK')
        print('Registros de nivel superior:',counts[0])
        print('Colecciones:',counts[1])
    except (OSError,ValueError,KeyError,subprocess.CalledProcessError):
        p.exit(1,'Connection or Keychain check failed.\n')
if __name__=='__main__': main()
