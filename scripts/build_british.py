"""Build British first-name and surname lists.

Sources
  * names-dataset 3.3.1 (Remy, 2021): first & last names with per-country ranks
    from 533M public Facebook profiles.  pip install names-dataset
  * Jorg Michael's nam_dict.txt (shipped with gender-guesser): ~48k first names
    with gender and frequency per country.  pip install gender-guesser

Usage: python build_british.py <site-packages dir> <out dir>
"""
import gzip, json, os, pickle, re, sys

SP, OUT = sys.argv[1], sys.argv[2]
fn = pickle.load(gzip.open(f'{SP}/names_dataset/v3/first_names.pkl.gz'))
ln = pickle.load(gzip.open(f'{SP}/names_dataset/v3/last_names.pkl.gz'))

# ---------- nam_dict.txt ----------
GB_COL = 30
COLS = ['GB','IE','US','IT','MT','PT','ES','FR','BE','LU','NL','FRISIA','DE','AT','CH','IS','DK','NO',
        'SE','FI','EE','LV','LT','PL','CZ','SK','HU','RO','BG','BA','HR','XK','MK','ME','RS',
        'SI','AL','GR','RU','BY','MD','UA','AM','AZ','GE','KZ','TR','ARAB','IL','CN','IN',
        'JP','KR','VN','OTHER']
EXOTIC = {'BA','XK','AL','AZ','KZ','TR','ARAB','CN','IN','JP','KR','VN'}
nd = {}
with open(f'{SP}/gender_guesser/data/nam_dict.txt', encoding='iso-8859-1') as f:
    for line in f:
        if line[:1] in '#=' or len(line) < 40:
            continue
        g = line[:2].strip()
        name = line[3:29].strip()
        if ' ' in name or '+' in name or not re.fullmatch(r"[A-Z][a-z'-]+", name):
            continue
        freqs = {}
        for i, c in enumerate(COLS):
            ch = line[GB_COL + i] if GB_COL + i < len(line) else ' '
            if ch.strip() and ch != '$':
                freqs[c] = int(ch, 16)
        # '?M'/'?F' = mostly male/female; treat as ambiguous
        gender = {'M': 'M', '1M': 'M', 'F': 'F', '1F': 'F'}.get(g, '?')
        e = nd.setdefault(name, {'M': 0, 'F': 0, '?': 0})
        e[gender] = max(e[gender], freqs.get('GB', 0))
        e.setdefault('freqs', {})
        for c, v in freqs.items():
            e['freqs'][c] = max(e['freqs'].get(c, 0), v)

# Names that are unmistakably of Arabic / South Asian / African / East Asian
# origin.  Belt-and-braces on top of the frequency test.
FOREIGN = re.compile(r'^(Mu?h?amm?[ae]d|Moh?amm?[ae]d|Ahm[ae]d|Abd|Abu|Ali$|Amir|Hass?an|Huss?|'
                     r'Khal|Kha|Ibrah|Yus|Usm|Omar|Umar|Fat|Ays|Aish|Zain|Zay|Nur|Noor|Jas[pwvk]|Gur|Har(preet|jit|j$|deep|vinder|man)|'
                     r'Raj|Moh|Sing|Kaur|Aa|Mir$|Mirza|Sal(i|eem)|Kar(im|eem)|Rah|Isa$|Ism|Amin|Ami?ra)', re.I)

def gb_native_first(name):
    e = nd.get(name)
    if not e:
        return None
    fr = e['freqs']
    g = fr.get('GB', 0)
    if g < 1 or FOREIGN.match(name):
        return None
    exotic = max([v for c, v in fr.items() if c in EXOTIC] or [0])
    if exotic >= g:
        return None
    continental = max([v for c, v in fr.items() if c not in EXOTIC | {'GB', 'IE', 'US', 'MT'}] or [0])
    if continental - g > 4:
        return None
    if e['M'] > e['F'] + 2 or (e['M'] and not e['F']):
        return 'M'
    if e['F'] > e['M'] + 2 or (e['F'] and not e['M']):
        return 'F'
    if not e['M'] and not e['F'] and e['?']:
        gd = fn.get(name, {}).get('gender', {})  # fall back to names-dataset
        for gg in 'MF':
            if gd.get(gg, 0) >= 0.85:
                return gg
    return None  # unisex / ambiguous: skip

first = {'M': [], 'F': []}
seen = set()
ranked = sorted((v['rank']['GB'], n) for n, v in fn.items() if 'GB' in v['rank'])
for _, n in ranked:
    g = gb_native_first(n)
    if g:
        # cross-check gender with names-dataset
        gd = fn[n]['gender']
        if gd.get(g, 0) >= 0.6:
            first[g].append(n); seen.add(n)
# Then add any other GB-frequent names from nam_dict (by GB frequency)
extra = sorted(((-e['freqs'].get('GB', 0), n) for n, e in nd.items() if n not in seen))
for _, n in extra:
    g = gb_native_first(n)
    gd = fn.get(n, {}).get('gender') or {g: 1}
    if g and nd[n]['freqs'].get('GB', 0) >= 2 and gd.get(g, 0) >= 0.6:
        first[g].append(n)

# Popular modern GB names that nam_dict (2008) under-records: GB-ranked in
# names-dataset, used overwhelmingly by men or women, absent from every
# Middle-Eastern / Asian column of nam_dict, and not a nickname.
ANGLO = {'GB', 'IE', 'US', 'CA', 'AU', 'NZ'}
NICK = re.compile(r'(o|z|zz|s|x|ey|ie|y|ee|i)$')
have = set(first['M']) | set(first['F'])
for r, n in ranked:
    if r > 3000 or n in have or FOREIGN.match(n) or not re.fullmatch(r'[A-Z][a-z]{3,}', n):
        continue
    v, e = fn[n], nd.get(n)
    share = sum(x for c, x in v['country'].items() if c in ANGLO) / sum(v['country'].values())
    if e is None:
        if r > 1200 or NICK.search(n) or share < 0.7:
            continue
    else:
        fr = e['freqs']
        if any(fr.get(c) for c in EXOTIC) or fr.get('GB', 0) > 0:
            continue
        if share < 0.5 or fr.get('LV') or fr.get('LT') or (len(n) < 5 and r > 300):
            continue
    for gg in 'MF':
        if v['gender'].get(gg, 0) >= 0.9 and (e is None or e[gg] >= e['MF'.replace(gg, '')]):
            first[gg].append(n)

# ---------- surnames ----------
ANGLO = {'GB', 'IE', 'US', 'CA', 'AU', 'NZ'}
NEUTRAL = {'NG', 'GH', 'JM', 'ZA', 'KE', 'UG', 'ZW', 'ZM', 'TT', 'BS', 'BB', 'MW', 'SL', 'LR', 'BW', 'NA', 'BZ', 'GY', 'MT', 'GI', 'IM', 'JE', 'GG'}
FOREIGN_SUR = re.compile(r'(^(Mc?[A-Z]?)?(Khan|Patel|Singh|Shah|Ahmed|Ali|Hussa?in|Rahman|Begum|Miah|'
                         r'Uddin|Malik|Iqbal|Mahmood|Akhtar|Chowdh|Kaur|Sharma|Gupta|Rai|Mohamm|Muhamm|'
                         r'Abd|Abu|Al-|El-|Nguyen|Tran|Luu$|Ngo$|Pham$|Le$|Vu$|Huynh|Phan$|Truong|Dang$|Bui$|Wang|Zhang|Chen|Liu|Wong|Chan|Kim|Park))', re.I)
lat = re.compile(r"^(?:Mc|Mac|O')?[A-Z][a-z]+(?:-[A-Z][a-z]+)?$")
# Diaspora surnames (Punjabi, Gujarati, East Asian, Somali) that are common in
# the UK but are not of British origin; found by inspecting names with any
# South/East Asian share in names-dataset.
DIASPORA = set('''Popat Sheth Parikh Lall Gulati Nayee Mudhar Nandra Chotai Padhiar Jagpal Gudka Mohindra Sihra
Umarji Ramgi Guled Duong Jeong Seo Kwon Ahn Trinh Doan Baek Luong Thaker Hothi Bharj Jheeta Dhinsa Brar Aujla
Bains Sodhi Rattan Bhachu Pindoria Dhokia Bhudia Gill-Singh Virani Gorasia Lodhia Jogia Ghedia Gadhia Bhakta'''.split())
DIASPORA_RE = re.compile(r'((?<!Omel)ia$|wal$|^(Bh|Dh|Kh|Jh)|chh|ani$|^Sandh(u|ar)$|^Sidhu$)')
female_first = {n for n, e in nd.items() if e['F'] and not e['M']}
# US Census 1990 surname list (88,799 names, shipped with the `names` package)
census = {l.split()[0].title() for l in open(f'{SP}/names/dist.all.last')}
from english_words import get_english_words_set  # pip install english-words
words = get_english_words_set(['web2'], lower=True)
ASIA_AFRICA = {'IN','PK','BD','LK','NP','AF','IR','IQ','SA','AE','EG','JO','SY','LB','KW','QA','OM','YE','MA','DZ','TN','LY','SD',
               'TR','CN','HK','TW','MY','SG','ID','TH','VN','PH','KR','JP','NG','GH','KE','UG','ZW','ZM','MW','SL','LR','CM','SO','ET','TZ','RW','CD','SN','CI'}
surnames = []
for r, n in sorted((v['rank']['GB'], n) for n, v in ln.items() if 'GB' in v['rank']):
    if not lat.match(n) or len(n) < 3 or FOREIGN_SUR.match(n) or n in DIASPORA or DIASPORA_RE.search(n):
        continue
    c = ln[n]['country']
    tot = sum(v for k, v in c.items() if k not in NEUTRAL)
    ang = sum(v for k, v in c.items() if k in ANGLO)
    if not tot or ang / tot < 0.6 or ang / sum(c.values()) < 0.45:
        continue
    # ranked among the top names of an Asian/African/Middle-Eastern country but
    # not of a historically British-surnamed one -> not native
    if any(k in ASIA_AFRICA for k in ln[n]['rank']) and n not in census:
        continue
    if n in female_first:
        continue
    fr = fn.get(n, {}).get('rank', {}).get('GB')
    if fr and r > 1000 and fr * 10 < r:   # mostly a first name used as a surname on Facebook
        continue
    low = n.lower()
    if (low in words or (low.endswith('s') and low[:-1] in words)) and n not in census:
        continue
    surnames.append(n)

def fix(n):  # Mcdonald -> McDonald
    return re.sub(r"^(Mc|Mac(?=[bcdfghklmnqrstvwz][aeiouy]?[a-z]{3,})|O')([a-z])", lambda m: m[1] + m[2].upper(), n) if n.startswith(('Mc', "O'")) else n
surnames = [fix(s) for s in surnames]

os.makedirs(OUT, exist_ok=True)
data = {'male': first['M'], 'female': first['F'], 'surnames': surnames}
for k, v in data.items():
    print(k, len(v))
json.dump(data, open(f'{OUT}/british.json', 'w'), ensure_ascii=False, separators=(',', ':'))
