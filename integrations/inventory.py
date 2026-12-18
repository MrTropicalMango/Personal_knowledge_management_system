"""Read-only PKM inventories. Outputs private JSON snapshots."""
import argparse, datetime, json, os, pathlib, subprocess, tempfile, time
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.parse import urlencode
from urllib.error import HTTPError
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): return None
def get(url, headers):
    for attempt in range(5):
        try:
            with build_opener(NoRedirect()).open(Request(url,headers=headers),timeout=60) as r:
                return json.load(r),r.headers
        except HTTPError as e:
            if e.code not in (429,500,502,503,504) or attempt==4: raise
            delay=e.headers.get('Retry-After','')
            time.sleep(int(delay) if delay.isdigit() else 2**attempt)
def zotero_pages(base, endpoint, headers, fetch=get):
    rows=[]; version=None; total=None; seen=set()
    while True:
        batch,h=fetch(base+endpoint+'?'+urlencode({'limit':100,'start':len(rows),'format':'json'}),headers)
        v=h.get('Last-Modified-Version'); t=int(h['Total-Results'])
        if v is None or (version is not None and (v!=version or t!=total)):
            raise RuntimeError('Zotero changed during inventory; retry.')
        version,total=v,t
        for item in batch:
            if item['key'] in seen: raise RuntimeError('Duplicate page key')
            seen.add(item['key']); rows.append(item)
        if len(rows)==total: return rows,version
        if not batch or len(rows)>total: raise RuntimeError('Incomplete Zotero pagination')
        if h.get('Backoff','').isdigit(): time.sleep(int(h['Backoff']))
def zotero(user):
    if not user.isascii() or not user.isdigit(): raise ValueError('Numeric user ID required')
    secret=subprocess.run(['/usr/bin/security','find-generic-password','-s','PKM-Zotero-Integration','-a',user,'-w'],capture_output=True,text=True,check=True).stdout.strip()
    if not secret: raise RuntimeError('Empty Keychain credential')
    base='https://api.zotero.org/users/'+user
    headers={'Zotero-API-Key':secret,'Zotero-API-Version':'3','Accept':'application/json'}
    items,v=zotero_pages(base,'/items',headers)
    collections,w=zotero_pages(base,'/collections',headers)
    if v!=w: raise RuntimeError('Library changed between endpoints; retry.')
    return {'version':v,'items':items,'collections':collections,'counts':{'items':len(items),'top_level':sum(not i['data'].get('parentItem') for i in items),'collections':len(collections)}}
def drive(root, service):
    rows=[]; folders=[(root,'')]; visited=set()
    while folders:
        parent,path=folders.pop()
        if parent in visited: raise RuntimeError('Repeated folder ID')
        visited.add(parent); token=None; tokens=set()
        while True:
            page=service.files().list(q=f"'{parent}' in parents and trashed = false",fields='nextPageToken,incompleteSearch,files(id,name,mimeType,parents,size,md5Checksum,modifiedTime,webViewLink,shortcutDetails)',pageSize=1000,pageToken=token,supportsAllDrives=True,includeItemsFromAllDrives=True).execute(num_retries=4)
            if page.get('incompleteSearch'): raise RuntimeError('Incomplete Drive search')
            for f in page.get('files',[]):
                rel=path+'/'+f['name']; rows.append(dict(f,relative_path=rel))
                if f['mimeType']=='application/vnd.google-apps.folder': folders.append((f['id'],rel))
            token=page.get('nextPageToken')
            if not token: break
            if token in tokens: raise RuntimeError('Repeated Drive page token')
            tokens.add(token)
    if len({f['id'] for f in rows})!=len(rows): raise RuntimeError('Repeated Drive file ID')
    return {'root_id':root,'entries':rows,'counts':{'folders':len(visited)-1,'files':len(rows)-len(visited)+1}}
def drive_service(client):
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    credentials=InstalledAppFlow.from_client_secrets_file(client,['https://www.googleapis.com/auth/drive.metadata.readonly']).run_local_server(port=0)
    return build('drive','v3',credentials=credentials,cache_discovery=False)
def save(data,out):
    out=pathlib.Path(out).expanduser(); out.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    data={'captured_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),**data}
    fd,tmp=tempfile.mkstemp(dir=out.parent,prefix='.inventory-')
    try:
        with os.fdopen(fd,'w') as f: json.dump(data,f,ensure_ascii=False,indent=2)
        os.replace(tmp,out)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
def main():
    p=argparse.ArgumentParser(); p.add_argument('source',choices=['zotero','drive']); p.add_argument('--user'); p.add_argument('--root'); p.add_argument('--client'); p.add_argument('--out',required=True); a=p.parse_args()
    if a.source=='zotero':
        if not a.user or not a.user.isdigit(): p.error('--user required (numeric)')
        data=zotero(a.user)
    else:
        if not a.root or not a.client: p.error('--root and --client required')
        if not all(c.isalnum() or c in '-_' for c in a.root): p.error('Invalid root ID')
        data=drive(a.root,drive_service(a.client))
    save(data,a.out); print(json.dumps(data['counts'],ensure_ascii=False)); print('Inventario guardado localmente; fuentes sin modificaciones.')
if __name__=='__main__': main()
