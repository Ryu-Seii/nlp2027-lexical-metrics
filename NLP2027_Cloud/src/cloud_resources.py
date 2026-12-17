from pathlib import Path
import hashlib, io, json, zipfile, urllib.request, urllib.parse

BASE = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((BASE/'reference_manifest.json').read_text())

def validate(name, data):
    if hashlib.sha256(data).hexdigest() != MANIFEST[name]['sha256']:
        raise ValueError(f'{name}: SHA-256 不一致。研究版と同じTSVを指定してください。')
    return data

def download(name):
    spec = MANIFEST[name]
    url = urllib.parse.quote(spec['url'], safe=':/%?=&')
    req = urllib.request.Request(url, headers={'User-Agent':'Mozilla/5.0 NLP2027 research tool'})
    with urllib.request.urlopen(req, timeout=45) as response:
        blob = response.read(100_000_001)
    if len(blob)>100_000_000: raise ValueError('Archive too large')
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        for member in archive.infolist():
            if Path(member.filename).name == spec['filename'] and member.file_size < 100_000_000:
                return validate(name, archive.read(member))
    raise ValueError('Expected TSV not found in official archive')
