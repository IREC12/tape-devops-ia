"""Snapshot público de GitHub; no publica claves ni inventa métricas."""
import argparse
import datetime as dt
import json
import os
import shutil
from pathlib import Path
from ai_devops import gh, public_repo, pick

ROOT=Path(__file__).resolve().parents[1]


def snapshot(repo, token=None):
    info=public_repo(repo,token)
    runs=gh(repo,'/actions/runs?per_page=100',token)['workflow_runs']
    runs=[pick(r,('id','name','status','conclusion','html_url','head_sha','head_branch','created_at','updated_at','path')) for r in runs]
    own=[r for r in runs if r.get('path','').split('/')[-1].startswith('tape-')]
    releases=[pick(r,('tag_name','published_at','prerelease','draft','html_url')) for r in gh(repo,'/releases?per_page=10',token)]
    return {'estado':'GITHUB_API','repo':repo,'fecha_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'rama':info.get('default_branch'),
            'muestra_total':len(runs),'runs':own,'releases':releases,
            'limite':'Últimos 100 runs del repositorio como máximo; se muestran solo workflows tape-*. No es monitoreo en tiempo real ni confirma existencia de imagen.'}


def metrics(data):
    runs=data.get('runs',[])
    return {'total':len(runs),'success':sum(r.get('conclusion')=='success' for r in runs),'failure':sum(r.get('conclusion')=='failure' for r in runs),'other':sum(r.get('conclusion') not in ('success','failure') for r in runs)}


def build(data,out):
    out.mkdir(parents=True,exist_ok=True)
    for name in ('index.html','styles.css','app.js'):
        shutil.copyfile(ROOT/'dashboard'/name,out/name)
    data=dict(data,metricas=metrics(data))
    (out/'data').mkdir(exist_ok=True)
    (out/'data'/'dashboard.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    return data


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--repo',default=os.getenv('GITHUB_REPOSITORY',''))
    p.add_argument('--out',type=Path,default=Path('_site'))
    p.add_argument('--offline',action='store_true',help='Vista previa sin datos; no publicar como evidencia')
    a=p.parse_args()
    data={'estado':'SIN_DATOS','repo':'','runs':[],'releases':[],'limite':'Vista previa local; no se consultó GitHub.'} if a.offline else snapshot(a.repo,os.getenv('GITHUB_TOKEN'))
    result=build(data,a.out)
    print(json.dumps(result['metricas'],ensure_ascii=False))
    print(result['estado'])


if __name__=='__main__':
    main()
