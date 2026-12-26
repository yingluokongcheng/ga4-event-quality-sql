"""Download a pinned, third-party GA4 event extract; no Google Cloud account."""
import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
REPO = 'DavidKingGH/dbt_portfolio_project_1'
COMMIT = '41c4ee829b7c18cdb52810686768edfa035a42e0'


def verify(entry, content, name):
    if len(content) != entry['size']:
        raise ValueError(f'Size mismatch: {name}')
    blob = hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
    if blob != entry['sha']:
        raise ValueError(f'Git blob mismatch: {name}')
    digest = hashlib.sha256(content).hexdigest()
    if entry.get('sha256') and entry['sha256'] != digest:
        raise ValueError(f'SHA-256 mismatch: {name}')
    return {**entry, 'sha256': digest}


def cache_verified(dest, content):
    # Close before replacement on Windows. Partial writes never match *.parquet.
    tmp = tempfile.NamedTemporaryFile(dir=dest.parent, delete=False)
    staged = Path(tmp.name)
    try:
        with tmp:
            tmp.write(content)
        staged.replace(dest)
    finally:
        staged.unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--verify-only', action='store_true')
    args = ap.parse_args()
    manifest_path = ROOT / 'provenance/source_manifest.json'
    pinned = manifest_path.exists()
    if pinned:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    else:
        if args.verify_only:
            raise SystemExit('No manifest. Run download.py first.')
        with urllib.request.urlopen(f'https://api.github.com/repos/{REPO}/git/trees/{COMMIT}?recursive=1', timeout=60) as response:
            tree = json.load(response)
        if tree.get('truncated'):
            raise ValueError('Incomplete upstream file list')
        files = [x for x in tree['tree'] if x['path'].startswith('ga4_data/fct/fact_events/') and x['path'].endswith('.parquet')]
        manifest = {'repository': REPO, 'commit': COMMIT, 'scope': 'third-party flattened event extract, not verified against Google original', 'files': files}
    raw = ROOT / 'data/raw'
    entries = manifest['files']
    names = {Path(f['path']).name for f in entries}
    if not entries or len(names) != len(entries) or (pinned and any(not f.get('sha256') for f in entries)):
        raise ValueError('Expected a nonempty manifest with unique filenames and SHA-256 hashes')
    cached = {p.name for p in raw.glob('*.parquet')}
    if cached - names or (args.verify_only and cached != names):
        raise ValueError('Local Parquet files do not match the manifest')
    if not args.verify_only:
        raw.mkdir(parents=True, exist_ok=True)

    def get(entry):
        dest = raw / Path(entry['path']).name
        if args.verify_only:
            return verify(entry, dest.read_bytes(), dest.name)
        if dest.exists():
            try:
                return verify(entry, dest.read_bytes(), dest.name)
            except ValueError:
                pass  # Keep the existing file until a replacement verifies.
        req = f'https://raw.githubusercontent.com/{REPO}/{COMMIT}/{entry["path"]}'
        with urllib.request.urlopen(req, timeout=90) as response:
            content = response.read()
        verified = verify(entry, content, dest.name)
        cache_verified(dest, content)
        return verified

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        manifest['files'] = list(pool.map(get, entries))
    if not pinned:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with manifest_path.open('x', encoding='utf-8', newline='\n') as output:
            output.write(json.dumps(manifest, indent=2)+'\n')
    print(f'Verified {len(manifest["files"])} files; {sum(x["size"] for x in manifest["files"]):,} bytes')

if __name__ == '__main__':
    main()
