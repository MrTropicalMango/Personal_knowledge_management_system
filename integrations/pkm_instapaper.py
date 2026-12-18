"""Read-only Instapaper API v2 connection test."""
import argparse, getpass, json, subprocess, sys
import urllib.request, urllib.error
SERVICE = 'PKM-Instapaper-Integration'
ACCOUNT = 'personal-access-token'
BASE = 'https://www.instapaper.com/api/2'
class ConnectorError(Exception): pass
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None
def request_me(token, opener=None):
    if not token or any(c.isspace() for c in token):
        raise ConnectorError('Token vacío o inválido.')
    req = urllib.request.Request(BASE+'/me', headers={'Authorization':'Bearer '+token,'Accept':'application/json'}, method='GET')
    try:
        with (opener or urllib.request.build_opener(NoRedirect())).open(req, timeout=30) as response:
            data=json.load(response)
    except urllib.error.HTTPError as exc:
        raise ConnectorError(f'HTTP {exc.code}: respuesta inesperada') from None
    except (OSError, ValueError):
        raise ConnectorError('Error de red o respuesta JSON inválida.') from None
    if not isinstance(data,dict) or type(data.get('id')) is not int or not isinstance(data.get('username'),str) or type(data.get('premium')) is not bool:
        raise ConnectorError('Respuesta de cuenta incompleta o inesperada.')
    return data
def keychain_token():
    result=subprocess.run(['/usr/bin/security','find-generic-password','-s',SERVICE,'-a',ACCOUNT,'-w'],capture_output=True,text=True)
    if result.returncode: raise ConnectorError('No se pudo leer el llavero. Revisa la entrada y sus permisos.')
    return result.stdout.strip()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('command',choices=['test','check-token'])
    a=p.parse_args()
    try:
        token=getpass.getpass('Token (entrada oculta): ').strip() if a.command=='check-token' else keychain_token()
        data=request_me(token)
        print('Conexión Instapaper: OK')
        print('Premium: '+('Sí' if data['premium'] else 'No'))
        print('Modo: solo lectura. No se modificaron artículos.')
        return 0
    except (ConnectorError,OSError,EOFError) as exc:
        print(str(exc) if isinstance(exc,ConnectorError) else 'No se pudo acceder a la credencial.',file=sys.stderr)
        return 1
if __name__=='__main__': sys.exit(main())
