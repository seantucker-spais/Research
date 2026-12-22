import json, pathlib, datetime, re
from urllib.parse import urlparse
root=pathlib.Path(__file__).resolve().parents[1]
docs=root/'docs'
d=json.loads((docs/'research.json').read_text())
assert d['schemaVersion']==1
datetime.date.fromisoformat(d['updated'])
assert [g['id'] for g in d['groups']]==['ontology','geospatial','adaptive','mapping']
ids={g['id'] for g in d['groups']}
assert len({a['id'] for a in d['artifacts']})==len(d['artifacts'])
def url(v):
    u=urlparse(v)
    assert (u.scheme=='https' and u.netloc) or (not u.scheme and not u.netloc and '..' not in pathlib.PurePosixPath(u.path).parts and (docs/u.path).is_file()),v
    assert not (u.scheme=='https' and u.hostname=='github.com' and any('/'+p+'/' in u.path for p in ['GeoGlades','MapLLM','AutoMap'])), v
for g in d['groups']:
    assert re.fullmatch(r'#[a-fA-F0-9]{6}',g['color'])
    assert all(g[k] for k in ['name','question','summary','related','projects'])
    for p in g['projects']:
        assert all(p[k] for k in ['name','status','summary'])
        if 'source' in p:url(p['source'])
for a in d['artifacts']+d['publications']:
    assert a['group'] in ids and a['title'] and a['type']
    url(a['url']);url(a['source'])
for t in d['timeline']:
    datetime.date.fromisoformat(t['date']);url(t['url'])
assert d['timeline']==sorted(d['timeline'],key=lambda t:t['date'],reverse=True)
assert json.loads((docs/'samples/dcge-nyc.geojson').read_text())['type']=='FeatureCollection'
assert (docs/'samples/LICENSE.txt').is_file()
print('Catalog, references, timeline, public-only link policy and local map fixture passed.')
