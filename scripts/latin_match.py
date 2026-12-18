"""Find the real-world Latin spelling of an Arabic name.

names-dataset also holds Latin-script names typed by Iraqis themselves
(e.g. Haider, Zahraa, Alobaidy).  For an Arabic name we build a permissive
regex from its consonant skeleton and pick the matching Latin spelling that is
most popular in Iraq (then across Arab countries).
"""
import re

ALT = {
    'ب': 'b', 'ت': 't', 'ط': 't', 'ث': '(?:th|s|t)', 'ج': '(?:j|dj)', 'ح': 'h', 'ه': 'h',
    'خ': 'kh', 'د': 'd', 'ذ': '(?:dh|th|z|d)', 'ر': 'r', 'ز': 'z', 'س': 's', 'ص': 's',
    'ش': 'sh', 'ض': '(?:dh|d|z)', 'ظ': '(?:dh|th|z|d)', 'غ': '(?:gh|g)', 'ف': 'f',
    'ق': '(?:q|k|g)', 'ك': '(?:k|ck)', 'ل': 'l', 'م': 'm', 'ن': 'n', 'گ': 'g', 'چ': 'ch',
}
SV = '[aeiou]?'                     # short-vowel slot
CLUSTER_OK = re.compile(r'^(?:[aeiou]|[^aeiou][aeiouy]|kh|gh|sh|th|dh|ch)', re.I)
GL = 'عءأإئؤآ'

def pattern(ar, shadda=frozenset()):
    """shadda: indexes of letters the diacritiser marked as doubled."""
    p = []
    n = len(ar)
    i = 0
    while i < n:
        c = ar[i]
        last = i == n - 1
        first = i == 0
        nxt = ar[i + 1] if i + 1 < n else ''
        if c in ALT:
            a = ALT[c]
            dbl = i in shadda or c in 'سبتدرلمنقزجك' and i in shadda
            if dbl:
                p.append(f'(?:{a})(?:{a})?')
            else:
                p.append(f'(?:{a})')
            if not last and nxt not in 'اويىة':
                # after a long vowel, a consonant before the final one needs a vowel (Basil, not Basl)
                prev = ar[i - 1] if i else ''
                if i == n - 2 and (prev in 'اوي' and i >= 2 or prev == 'آ'):
                    p.append('[aeiou]')
                else:
                    p.append(SV)
        elif first and (c in GL or c == 'ا'):
            if nxt == 'ا':
                p.append('(?:a|aa|ae)'); i += 1
            elif c == 'أ':
                p.append('(?:a|o|u|aa|ou|oo)')
            elif c == 'إ':
                p.append('(?:i|e|ee)')
            else:
                p.append('[aeiou]{1,2}')
        elif c in GL:
            if last:
                p.append("[a']")
            elif c == 'ؤ':
                p.append("(?:u|o|ou|oo|')(?:a|aa)?" if nxt == 'ا' else "(?:u|o|ou|oo|')")
                if nxt == 'ا':
                    i += 1
            elif c == 'ئ':
                p.append("(?:e|i|ei|ee|y|')")
            elif nxt == 'ا':
                p.append("(?:a|aa|'a|ae)"); i += 1
            else:
                p.append("(?:a|aa|e|ee|')?")
        elif c == 'ا':
            p.append('(?:a|aa)')
        elif c == 'ى':
            p.append('(?:a|aa|ah)')
        elif c == 'ة':
            p.append('(?:a|ah|e|eh)')
        elif c == 'و':
            if first:
                p.append('w[aeiou]?')
            elif last:
                p.append('(?:o|u|ou|oo|w)')
            else:
                p.append('(?:w[aeiou]?|o|u|oo|ou|ow|aw)')
        elif c == 'ي':
            if first:
                p.append('y[aeiou]?')
            elif last:
                p.append('(?:y|i|ee|ey|ie|iy)')
            else:
                p.append('(?:y[aeiou]?|i|ee|ei|ai|ay|ey|ie)')
        else:
            return None
        i += 1
    return re.compile('^' + ''.join(p) + '$', re.I)

class LatinIndex:
    def __init__(self, d, arab, gender=None, last=False):
        self.items = []
        for n, v in d.items():
            if not re.fullmatch(r"[A-Za-z][A-Za-z'\-]*", n):
                continue
            r = v['rank']
            if not any(c in r for c in arab):
                continue
            if gender and v['gender'].get(gender, 0) < 0.5:
                continue
            key = n.lower()
            had_al = False
            if last:
                m = re.match(r"^(?:al|el)-?(?=[a-z]{3})", key)
                if m:
                    key = key[m.end():]; had_al = True
            key = key.replace('-', '').replace("'", "'")
            if not CLUSTER_OK.match(key):
                continue
            score = (-min(3, sum(1 for c in r if c in arab)), 0 if 'IQ' in r else 1, r.get('IQ', 10**6))
            self.items.append((score, key, had_al, n))
        self.items.sort()

    def find(self, ar, prefer_i=False, shadda=frozenset()):
        pat = pattern(ar, shadda)
        if pat is None:
            return None
        hits = []
        for score, key, had_al, orig in self.items:
            if pat.match(key):
                hits.append(key)
                if not prefer_i or len(hits) >= 6:
                    break
        if not hits:
            return None
        if prefer_i:   # nisba surnames: Al-Shammari rather than Al-Shamary
            for h in hits:
                if h.endswith('i') and not h.endswith('ii'):
                    return h
        return hits[0]
