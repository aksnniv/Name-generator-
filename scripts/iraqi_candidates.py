"""Collect Iraqi name candidates from names-dataset (Arabic script).

Usage: python iraqi_candidates.py <site-packages dir> <out.json>
Writes {male: [...], female: [...], nisba: [...]} – canonical spellings, ordered
by Iraqi popularity, after automatic cleaning.  Manual blocklists are applied
later in build_iraqi.py.
"""
import gzip, json, pickle, re, sys

SP, OUT = sys.argv[1], sys.argv[2]
fn = pickle.load(gzip.open(f'{SP}/names_dataset/v3/first_names.pkl.gz'))
ln = pickle.load(gzip.open(f'{SP}/names_dataset/v3/last_names.pkl.gz'))
AR = re.compile(r'^[\u0621-\u063A\u0641-\u064A]{3,}$')
ARAB = {'IQ','SA','EG','JO','SY','LB','KW','AE','QA','OM','BH','YE','PS','LY','TN','DZ','MA','SD'}

def key(n):
    n = re.sub('[أإآ]', 'ا', n)
    return n.replace('ة', 'ه').replace('ى', 'ي')

def iq_rank(v):
    return v['rank'].get('IQ', 10**6 - v['country'].get('IQ', 0) * 1000)

JUNK_FIRST = re.compile(r'^(ال|ابو|أبو|ابن|أبن|بنت|عاشق|قلب|حبيبت|ياروح|ياحسين|ياعلي)|^(ام|أم|امي|أمي|ست|حب)$|(ةة|تهم|تك|هم|كم|يي)$')

def collect_first(g, min_arab_ranks):
    groups = {}
    for n, v in fn.items():
        if not AR.match(n) or v['gender'].get(g, 0) < 0.85 or JUNK_FIRST.search(n):
            continue
        if 'IQ' not in v['rank'] and v['country'].get('IQ', 0) < 0.15:
            continue
        if sum(1 for c in v['rank'] if c in ARAB) < min_arab_ranks:
            continue
        groups.setdefault(key(n), []).append(n)
    return finalize(groups, fn)

def finalize(groups, d):
    out = []
    for k, vs in groups.items():
        vs.sort(key=lambda n: iq_rank(d[n]))
        best = vs[0]
        # prefer standard orthography if a variant exists: ة over final ه, hamza on initial alef
        for v in vs:
            if v.endswith('ة') and best.endswith('ه') and v[:-1] == best[:-1]:
                best = v
        for v in vs:
            if v[0] in 'أإآ' and best[0] == 'ا' and v[1:] == best[1:]:
                best = v
        out.append((min(iq_rank(d[x]) for x in vs), best))
    return [b for _, b in sorted(out)]

male = collect_first('M', 2)
female = collect_first('F', 1)

NIS = re.compile(r'^ال[\u0621-\u063A\u0641-\u064A]{2,}(ي|اوي|اني)$')
groups = {}
for n, v in ln.items():
    if not AR.match(n):
        continue
    if 'IQ' not in v['rank'] and v['country'].get('IQ', 0) < 0.2:
        continue
    m = re.sub(r'^(أل|إل|آل)', 'ال', n)
    if NIS.match(m):
        groups.setdefault(key(m), []).append(n)
nisba = []
for b in finalize(groups, ln):
    nisba.append(re.sub(r'^(أل|إل|آل)', 'ال', b))

json.dump({'male': male, 'female': female, 'nisba': nisba}, open(OUT, 'w'), ensure_ascii=False)
print(len(male), len(female), len(nisba))
