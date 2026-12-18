"""Arabic name -> English-style romanisation (common Iraqi spellings).

Vowels are restored with the Mishkal diacritiser (pip install mishkal), then
letters are mapped with simple, readable rules (no diacritics):
  حيدر -> Haidar, الجبوري -> Al-Jubouri, عبدالكريم -> Abdulkarim
"""
import re, warnings
warnings.filterwarnings('ignore')
import mishkal.tashkeel

_V = mishkal.tashkeel.TashkeelClass()
FATHA, DAMMA, KASRA, SUKUN, SHADDA = '\u064E', '\u064F', '\u0650', '\u0652', '\u0651'
TANWEEN = '\u064B\u064C\u064D'
CONS = {'ب': 'b', 'ت': 't', 'ث': 'th', 'ج': 'j', 'ح': 'h', 'خ': 'kh', 'د': 'd', 'ذ': 'dh',
        'ر': 'r', 'ز': 'z', 'س': 's', 'ش': 'sh', 'ص': 's', 'ض': 'dh', 'ط': 't', 'ظ': 'dh',
        'غ': 'gh', 'ف': 'f', 'ق': 'q', 'ك': 'k', 'ل': 'l', 'م': 'm', 'ن': 'n', 'ه': 'h',
        'ء': '', 'أ': '', 'إ': '', 'ؤ': '', 'ئ': '', 'ع': '', 'گ': 'g', 'چ': 'ch', 'پ': 'p'}
SPECIAL = {'عبدالله': 'Abdullah', 'محمد': 'Mohammed', 'علي': 'Ali', 'عائشة': 'Aisha',
           'الله': 'Allah', 'موسى': 'Musa', 'عيسى': 'Isa', 'يحيى': 'Yahya', 'مصطفى': 'Mustafa',
           'مرتضى': 'Murtadha', 'مجتبى': 'Mujtaba', 'مثنى': 'Muthanna', 'مقتدى': 'Muqtada',
           'ليلى': 'Laila', 'هدى': 'Huda', 'ضحى': 'Duha', 'ذوالفقار': 'Dhulfiqar', 'حسين': 'Hussein',
           'حسن': 'Hassan', 'عمر': 'Omar', 'عثمان': 'Othman', 'أحمد': 'Ahmed', 'محمود': 'Mahmoud',
           'إبراهيم': 'Ibrahim', 'إسماعيل': 'Ismail', 'يوسف': 'Yousif', 'فاطمة': 'Fatima',
           'زينب': 'Zainab', 'مريم': 'Maryam', 'نور': 'Noor', 'كاظم': 'Kadhim', 'هاشم': 'Hashim',
           'جاسم': 'Jassim', 'قاسم': 'Qasim', 'سعد': 'Saad', 'جعفر': 'Jaafar', 'رقية': 'Ruqaya',
           'آية': 'Aya', 'إسراء': 'Israa', 'زهراء': 'Zahraa', 'حوراء': 'Hawraa', 'دعاء': 'Duaa',
           'آلاء': 'Alaa', 'علاء': 'Alaa', 'ضياء': 'Dhiyaa', 'بهاء': 'Bahaa', 'شيماء': 'Shaimaa',
           'أسماء': 'Asmaa', 'مهدي': 'Mahdi', 'هادي': 'Hadi', 'مؤيد': 'Muayad', 'رؤوف': 'Raouf', 'عبد': 'Abd'}

def _diac(w):
    try:
        d = _V.tashkeel(w)
    except Exception:
        d = w
    d = re.sub(r'[^\u0621-\u0652\u0670]', '', d)
    # drop case ending on the last letter
    d = re.sub(f'[{TANWEEN}{FATHA}{DAMMA}{KASRA}{SUKUN}]+$', '', d)
    return d

LONG = set('اويىةآ')
def _fill_vowels(d):
    """Insert a fatha between two bare consonants the diacritiser left unvowelled."""
    res = []
    for i, c in enumerate(d):
        res.append(c)
        nxt = d[i + 1] if i + 1 < len(d) else ''
        if '\u0621' <= c <= '\u064A' and c not in LONG and nxt and '\u0621' <= nxt <= '\u064A' and nxt not in LONG:
            res.append(FATHA)
    return ''.join(res)

def _translit(d):
    d = re.sub(f'ي{SHADDA}$', 'ي', d)       # nisba -iyy -> -i
    d = _fill_vowels(d)
    out = []
    chars = list(d)
    i = 0
    prev_vowel = ''
    while i < len(chars):
        c = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else ''
        if c in (FATHA, DAMMA, KASRA):
            v = {FATHA: 'a', DAMMA: 'u', KASRA: 'i'}[c]
            out.append(v); prev_vowel = v; i += 1; continue
        if c in (SUKUN, SHADDA, '\u0670') or c in TANWEEN:
            i += 1; continue
        shadda = nxt == SHADDA
        if c == 'ا' or c == 'ى' or c == 'آ':
            if c == 'آ':
                out.append('aa' if out else 'A')
            elif i == 0:
                pass  # bare initial alef: vowel comes next
            else:
                if not out or out[-1] != 'a':
                    out.append('a')
                elif c != 'ى':
                    out.append('')
            prev_vowel = 'a'; i += 1; continue
        if c == 'ة':
            if not out or out[-1] not in 'aeiou':
                out.append('a')
            i += 1; continue
        if c == 'و':
            if out and out[-1] == 'u' and not shadda:
                i += 1; continue          # long u
            if out and out[-1][-1:] not in 'aeiou' and not shadda and nxt not in (FATHA, DAMMA, KASRA, 'ا'):
                out.append('ou'); i += 1; continue   # Karbouli, Hatroushi
            if out and out[-1] == 'a' and (not nxt or nxt == SUKUN or nxt in CONS or nxt in 'اوية'):
                out.append('w'); i += 1; continue
            out.append('ww' if shadda else 'w'); i += 1; continue
        if c == 'ي':
            if out and out[-1] == 'i' and not shadda:
                i += 1; continue          # long i
            if out and out[-1] == 'a' and not shadda and (not nxt or nxt == SUKUN or nxt in CONS):
                out.append('i'); i += 1; continue   # ay -> ai
            if not out or out[-1] in 'aeiou' or nxt in (FATHA, DAMMA, KASRA, SHADDA, 'ا', 'و'):
                out.append('yy' if shadda else 'y')
            else:
                out.append('i')
            i += 1; continue
        if c == 'ع':
            # Iraqi English convention: sa'd -> Saad, ja'far -> Jaafar
            if out and out[-1] == 'a' and nxt in ('', SUKUN) or (out and out[-1] == 'a' and nxt in CONS):
                out.append('a')
            i += 1; continue
        if c in ('ء', 'أ', 'إ', 'ؤ', 'ئ'):
            if c == 'إ' and nxt not in (KASRA,):
                out.append('i')
            elif c == 'أ' and not out and nxt not in (FATHA, DAMMA, KASRA):
                out.append('a')
            i += 1; continue
        if c in CONS:
            t = CONS[c]
            out.append(t + (t[-1] if shadda and len(t) == 1 else ('' if not shadda else t)) if shadda else t)
            i += 1; continue
        i += 1
    s = ''.join(out)
    s = re.sub(r'aa+', 'aa', s)
    s = re.sub(r'([^aeiou])\1\1+', r'\1\1', s)
    return s

def shadda_positions(w):
    """Indexes of letters in w that the diacritiser marks with shadda."""
    d = _diac(w)
    pos, j = set(), -1
    for ch in d:
        if '\u0621' <= ch <= '\u064A':
            j += 1
        elif ch == SHADDA:
            pos.add(j)
    return frozenset(pos)

def _word(w):
    if w in SPECIAL:
        return SPECIAL[w].lower()
    return _translit(_diac(w))

def romanize(name):
    """Romanise a single Arabic name (may be a compound like عبدالكريم)."""
    if ' ' in name:
        parts = name.split(' ')
        return ' '.join(romanize(p) if not p.startswith('ال') else 'al-' + romanize(p[2:]) for p in parts)
    if name in SPECIAL:
        return SPECIAL[name]
    if name.startswith('عبدال') and len(name) > 5:
        rest = name[5:]
        if rest == 'له':
            return 'Abdullah'
        return 'Abdul' + _word(rest).lower()
    if name.endswith('الدين') and len(name) > 5:
        return (_word(name[:-5]).rstrip('aeiou') + 'uddin').capitalize()
    if name.endswith('الله') and len(name) > 4:
        return (_word(name[:-4]).rstrip('aeiou') + 'allah').capitalize()
    if name.startswith('ال') and len(name) > 3:
        body = _word(name[2:])
        body = re.sub(r'^(.)\1', r'\1', body)       # sun-letter shadda
        body = re.sub(r'uri$', 'ouri', body)          # Iraqi spelling: Al-Jubouri
        return 'Al-' + body.capitalize()
    return _word(name).capitalize()

if __name__ == '__main__':
    import sys
    for w in sys.argv[1:]:
        print(w, romanize(w))
