#!/usr/bin/env python3
"""Auto-discover every app APK released by the owner's repos and extract its own
icon + name, so the store lists each app with its icon without manual work."""
import glob, json, os, re, subprocess, sys, tempfile, urllib.request, zipfile

OWNER = os.environ.get('OWNER', 'mumuhammadshamsherali123-arch')
SELF = 'msa-store'
TOK = os.environ.get('GITHUB_TOKEN', '')
OUT_JS = 'docs/auto.js'
ICON_DIR = 'docs/icons/auto'


def req(url):
    h = {'Accept': 'application/vnd.github+json', 'User-Agent': 'msa-store-sync'}
    if TOK:
        h['Authorization'] = 'Bearer ' + TOK
    return urllib.request.Request(url, headers=h)


def api(path):
    with urllib.request.urlopen(req('https://api.github.com' + path), timeout=60) as r:
        return json.load(r)


def download(url, dst):
    h = {'User-Agent': 'msa-store-sync'}
    with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=180) as r, open(dst, 'wb') as f:
        f.write(r.read())


def find_aapt2():
    roots = [os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT'), '/usr/local/lib/android/sdk']
    for r in roots:
        if r:
            c = sorted(glob.glob(os.path.join(r, 'build-tools', '*', 'aapt2')))
            if c:
                return c[-1]
    return None


AAPT2 = find_aapt2()


def badging(apk):
    if not AAPT2:
        return None, None
    try:
        out = subprocess.run([AAPT2, 'dump', 'badging', apk], capture_output=True, text=True, timeout=120).stdout
    except Exception:
        return None, None
    m = re.search(r"^application-label:'(.*)'$", out, re.M)
    label = m.group(1) if m else None
    best, bd = None, -1
    for d, p in re.findall(r"application-icon-(\d+):'([^']+)'", out):
        if p.lower().endswith(('.png', '.webp', '.jpg')) and int(d) > bd:
            best, bd = p, int(d)
    if not best:
        m = re.search(r"icon='([^']+)'", out)
        if m and m.group(1).lower().endswith(('.png', '.webp', '.jpg')):
            best = m.group(1)
    return label, best


def pick_icon(zf, path):
    names = zf.namelist()
    if path and path in names:
        base = os.path.basename(path)
        same = [n for n in names if n.startswith('res/') and os.path.basename(n) == base]
        return max(same, key=lambda n: zf.getinfo(n).file_size) if same else path
    cands = [n for n in names if re.search(r'res/[^/]*mipmap[^/]*/.*launcher.*\.(png|webp)$', n, re.I)]
    cands += [n for n in names if re.search(r'res/[^/]*drawable[^/]*/.*(icon|logo).*\.(png|webp)$', n, re.I)]
    if not cands:
        return None
    return max(cands, key=lambda n: zf.getinfo(n).file_size)


def main():
    old = []
    if os.path.exists(OUT_JS):
        try:
            old = json.loads(open(OUT_JS, encoding='utf-8').read().split('=', 1)[1].rstrip().rstrip(';'))
        except Exception:
            old = []
    oldmap = {o.get('apk'): o for o in old}
    os.makedirs(ICON_DIR, exist_ok=True)
    repos = []
    page = 1
    while True:
        batch = api(f'/users/{OWNER}/repos?per_page=100&page={page}&sort=pushed')
        repos += batch
        if len(batch) < 100:
            break
        page += 1
    apps = []
    for r in repos:
        name = r['name']
        if name == SELF or r.get('fork') or r.get('archived'):
            continue
        try:
            rels = api(f'/repos/{OWNER}/{name}/releases?per_page=5')
        except Exception:
            continue
        rel = next((x for x in rels if not x.get('draft') and any(a['name'].lower().endswith('.apk') for a in x.get('assets', []))), None)
        if not rel:
            continue
        asset = next(a for a in rel['assets'] if a['name'].lower().endswith('.apk'))
        url = asset['browser_download_url']
        stamp = asset.get('updated_at', '')
        prev = oldmap.get(url)
        if prev and prev.get('u') == stamp and prev.get('i') and os.path.exists('docs/' + prev['i']):
            apps.append(prev)
            continue
        label, icon_path, icon_rel = None, None, None
        with tempfile.TemporaryDirectory() as td:
            apk = os.path.join(td, 'a.apk')
            try:
                download(url, apk)
                label, icon_path = badging(apk)
                with zipfile.ZipFile(apk) as zf:
                    p = pick_icon(zf, icon_path)
                    if p:
                        ext = os.path.splitext(p)[1].lower()
                        fn = f'{name}{ext}'
                        with open(os.path.join(ICON_DIR, fn), 'wb') as f:
                            f.write(zf.read(p))
                        icon_rel = f'icons/auto/{fn}'
            except Exception as e:
                print('skip', name, e, file=sys.stderr)
                continue
        apps.append({
            'n': label or name.replace('-', ' ').replace('_', ' '),
            'i': icon_rel or '',
            'apk': url,
            'd': r.get('description') or '',
            'web': f'https://{OWNER}.github.io/{name}/' if r.get('has_pages') else '',
            'u': stamp,
        })
        print('app', name, '->', label, icon_rel)
    if not apps and old:
        print('no apps found; keeping old list')
        return
    apps.sort(key=lambda a: a['n'].lower())
    text = 'window.AUTO=' + json.dumps(apps, ensure_ascii=False, indent=0) + ';\n'
    if not os.path.exists(OUT_JS) or open(OUT_JS, encoding='utf-8').read() != text:
        open(OUT_JS, 'w', encoding='utf-8').write(text)
        print('auto.js updated:', len(apps), 'apps')
    else:
        print('no change')


if __name__ == '__main__':
    main()
