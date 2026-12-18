"""Wrap the built JSON lists as JS so index.html also works from file://.
Usage: python export_js.py <dir with british.json and iraqi.json> <site data dir>"""
import json, sys, os
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
for name, var in (('british', 'BRITISH'), ('iraqi', 'IRAQI')):
    d = json.load(open(os.path.join(src, f'{name}.json'), encoding='utf-8'))
    d = {k: d[k] for k in ('male', 'female', 'surnames')}
    with open(os.path.join(dst, f'{name}.js'), 'w', encoding='utf-8') as f:
        f.write(f'window.NAMES_{var}=')
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
        f.write(';\n')
    print(name, {k: len(v) for k, v in d.items()})
