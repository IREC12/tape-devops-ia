"""Verifica contenido OCI real en registry temporal, no autenticidad de firmas."""
import argparse
import gzip
import hashlib
import io
import json
import re
import tarfile
from pathlib import Path
from urllib.request import Request, urlopen

ACCEPT=', '.join(['application/vnd.oci.image.index.v1+json','application/vnd.oci.image.manifest.v1+json','application/vnd.docker.distribution.manifest.v2+json','application/octet-stream'])
def digest(data): return 'sha256:'+hashlib.sha256(data).hexdigest()
def read_blob(repo,kind,desc):
    ref=desc['digest']
    if not re.fullmatch(r'sha256:[0-9a-f]{64}',ref): raise ValueError('Digest inválido')
    with urlopen(Request(f'http://localhost:5000/v2/{repo}/{kind}/{ref}',headers={'Accept':ACCEPT}),timeout=30) as r: data=r.read()
    if digest(data)!=ref or ('size' in desc and len(data)!=desc['size']): raise ValueError('Digest o tamaño no coincide')
    return data

def tar_hashes(data):
    result={}
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:*') as t:
        for item in t:
            if item.isfile():
                name=item.name.removeprefix('./')
                if name in result: raise ValueError('Entrada duplicada')
                result[name]=digest(t.extractfile(item).read())
    return result

def check(reference,extracted,attestations):
    match=re.fullmatch(r'localhost:5000/(tape-packed):[^@]+@(sha256:[0-9a-f]{64})',reference)
    if not match: raise ValueError('Referencia no pertenece al registry de prueba')
    repo,ref=match.groups()
    root=json.loads(read_blob(repo,'manifests',{'digest':ref}))
    if root.get('schemaVersion')!=2 or not root.get('manifests'): raise ValueError('Índice OCI inválido')
    print('[PASS] Digest del índice OCI')
    content=att=None
    for desc in root['manifests']:
        manifest=json.loads(read_blob(repo,'manifests',desc))
        read_blob(repo,'blobs',manifest['config'])
        for layer in manifest['layers']:
            data=read_blob(repo,'blobs',layer)
            kind=layer['mediaType']
            if '.content.' in kind: content=data
            if '.attest.' in kind: att=data
    if content is None or att is None: raise ValueError('Faltan capas Tape')
    print('[PASS] Digests de manifiestos, configuración y capas')
    expected=tar_hashes(content)
    actual={p.relative_to(extracted).as_posix():digest(p.read_bytes()) for p in extracted.rglob('*') if p.is_file()}
    if not expected or expected!=actual: raise ValueError('Los archivos extraídos no coinciden con la capa OCI')
    print('[PASS] Archivos extraídos: nombres y SHA256 coinciden')
    att_bytes=attestations.read_bytes()
    if att_bytes!=gzip.decompress(att): raise ValueError('Atestaciones diferentes')
    statements=[json.loads(line) for line in att_bytes.splitlines() if line.strip()]
    if not statements: raise ValueError('Sin atestaciones')
    print(f'[PASS] Atestaciones conservadas ({len(statements)} declaraciones; no autenticación de firmas)')
    pattern=r'localhost:5000/tape-packed[^\s"\']*@sha256:[0-9a-f]{64}'
    refs=[]
    for p in extracted.rglob('*.yaml'):
        refs+=re.findall(pattern,p.read_text(encoding='utf-8'))
    if not refs: raise ValueError('No se encontraron referencias de imágenes reescritas por digest')
    for image in refs:
        read_blob(repo,'manifests',{'digest':image.split('@')[-1]})
    print('[PASS] Referencias reescritas por digest existen en el registro')
    print('5/5 verificaciones adicionales aprobadas (solo este paquete).')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True);p.add_argument('--extracted',type=Path,required=True);p.add_argument('--attestations',type=Path,required=True);a=p.parse_args()
    try: check(a.reference,a.extracted,a.attestations)
    except Exception as e: raise SystemExit('[FAIL] '+str(e))
