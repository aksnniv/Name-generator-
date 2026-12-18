"""Build the Iraqi name lists (Arabic script + romanisation).

Usage: python build_iraqi.py <site-packages dir> <out dir>
Needs: names-dataset, mishkal.  Uses the curation files in ./curation.
"""
import json, os, re, sys, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SP, OUT = sys.argv[1], sys.argv[2]

sys.argv = ['x', SP, os.path.join(OUT, '_iraqi_candidates.json')]
g = runpy.run_path(os.path.join(HERE, 'iraqi_candidates.py'))
fn, ln, key = g['fn'], g['ln'], g['key']
cand = json.load(open(sys.argv[2]))
os.remove(sys.argv[2])

from latin_match import LatinIndex
from romanize import romanize, shadda_positions, SPECIAL

def words(fname):
    out = []
    for l in open(os.path.join(HERE, 'curation', fname), encoding='utf-8'):
        if not l.startswith('#'):
            out += l.split()
    return out

def tsv(fname):
    out = []
    for l in open(os.path.join(HERE, 'curation', fname), encoding='utf-8'):
        if l.strip() and not l.startswith('#'):
            a, b = l.rstrip('\n').split('\t')
            out.append((a, b))
    return out

# ---------------- female ----------------
DROP_F = set('''زهرا حورا اسما عايشه شرين لبنا هنده سدرا سيدرا رندا رويدا نارمين نيرمين نريمان دانيا ديما
جومانة إشراقة اشرقت اريام آمل ريمة رقيا نوراء بنووته مهاوي سكنه زنبق زنبقة اناهيد زنوبيا كهرمانه شذرة خمائل
مواهب حورالعين مياسين ميامين اسنات سما حبيبية حبيبيت ادركيني أميرت أمورة امونة ياقوتة أمرأة يارة امة
ياسمينة أميرته اميرات اموله امخبله اموشه حبييه امانينا'''.split())
FIX_F = {'أسراء': 'إسراء', 'أبتهال': 'ابتهال', 'انسام': 'أنسام', 'انعام': 'أنعام', 'اخلاص': 'إخلاص',
         'اشجان': 'أشجان', 'اشراق': 'إشراق', 'انهار': 'أنهار', 'انفال': 'أنفال', 'احلام': 'أحلام',
         'اصايل': 'أصايل', 'اوراد': 'أوراد', 'نورالهدى': 'نور الهدى', 'نورالزهراء': 'نور الزهراء',
         'هبةالله': 'هبة الله', 'سميه': 'سمية', 'آميرة': 'أميرة'}
block_f = set(words('iraqi_female_block.txt')) | DROP_F
female_ar, seen = [], set()
for n in cand['female'] + words('iraqi_female_allow_extra.txt'):
    if n in block_f:
        continue
    n = FIX_F.get(n, n)
    if n.endswith('ه'):
        n = n[:-1] + 'ة'
    k = key(n)
    if k in seen:
        continue
    seen.add(k); female_ar.append(n)

# ---------------- male ----------------
male_ar = words('iraqi_male_allow.txt')

# ---------------- surnames ----------------
block_n = set(words('iraqi_nisba_block.txt'))
nisba_ar = [n for n in cand['nisba'] if n not in block_n]

ARAB = g['ARAB']
idx = {'M': LatinIndex(fn, ARAB, 'M'), 'F': LatinIndex(fn, ARAB, 'F'), 'L': LatinIndex(ln, ARAB, last=True)}

def cap(s):
    return '-'.join(p[:1].upper() + p[1:] for p in s.split('-'))

def latin(ar, kind):
    if ' ' in ar:                      # نور الهدى -> Noor al-Huda
        a, b = ar.split(' ', 1)
        first = latin(a, kind)
        second = b[2:] if b.startswith('ال') else b
        return f"{first} al-{latin(second, kind)}" if b.startswith('ال') else f"{first} {latin(b, kind)}"
    if ar in SPECIAL:
        return SPECIAL[ar]
    if kind == 'L' and ar.startswith('ال'):
        hit = idx['L'].find(ar[2:], prefer_i=True, shadda=shadda_positions(ar[2:]))
        return 'Al-' + cap(hit) if hit else romanize(ar)
    sh = shadda_positions(ar)
    hit = idx[kind].find(ar, shadda=sh) or (idx['L'].find(ar, shadda=sh) if kind != 'L' else idx['M'].find(ar, shadda=sh))
    return cap(hit) if hit else romanize(ar)

def build(names, kind):
    out, used = [], set()
    for ar in names:
        if key(ar) in used:
            continue
        used.add(key(ar)); out.append([latin(ar, kind), ar])
    return out

male = build(male_ar, 'M') + [[b, a] for a, b in tsv('iraqi_kurdish_male.tsv') if key(a) not in {key(x) for x in male_ar}]
female = build(female_ar, 'F') + [[b, a] for a, b in tsv('iraqi_kurdish_female.tsv')]
nisba = build(nisba_ar, 'L')
patronymic = [[la, ar] for la, ar in male]   # Iraqi surnames are very often a father's/grandfather's name
seen_s, surnames = set(), []
for la, ar in nisba + patronymic:
    if key(ar) not in seen_s:
        seen_s.add(key(ar)); surnames.append([la, ar])

data = {'male': male, 'female': female, 'surnames': surnames,
        'counts': {'nisba': len(nisba), 'patronymic': len(patronymic)}}
json.dump(data, open(os.path.join(OUT, 'iraqi.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
for k in ('male', 'female', 'surnames'):
    print(k, len(data[k]))
print(data['counts'])
