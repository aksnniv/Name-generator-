# Name Generator

A minimalist, static name generator set in Georgia with two options:

- **British English**: male / female first names and surnames
- **Iraqi**: male / female first names and surnames, shown in Latin letters and Arabic script

Open `index.html` in a browser; no server or build step is needed. Click a name to copy it.
"Common names only" limits each list to its most popular 15 %.

## Data

| | Male | Female | Surnames |
|---|---:|---:|---:|
| British English | 717 | 908 | 11,867 |
| Iraqi | 705 | 646 | 2,138 |

### Sources
- **names-dataset 3.3.1** (Philippe Rémy): first and last names with per-country ranks, built from
  533 million public Facebook profiles. It is the backbone of both languages.
- **nam_dict.txt** by Jörg Michael (shipped with `gender-guesser`): about 48,000 first names with gender and
  frequency in 55 countries. Used to confirm that a first name is genuinely British.
- **US Census 1990 surname list** (shipped with `names`): used to tell real surnames from
  joke words in social-media data.
- **Mishkal** Arabic diacritiser: only a fallback for romanising Arabic names that have no Latin spelling in the data.

### Filtering non-native names
- **British first names** must be recorded in Great Britain in nam_dict, must not be more frequent in any
  Middle-Eastern, Turkish, South or East Asian column than in Great Britain, and must not be far more common
  on the Continent. Names such as Muhammad, Abdullah, Abdul and Amirah are therefore excluded.
- **British surnames** must be used mainly in English-speaking countries (GB, IE, US, CA, AU, NZ). South Asian,
  East Asian, Arabic and other diaspora surnames are removed by rule and by a short reviewed list.
- **Iraqi names** come from Arabic-script names ranked in Iraq. Facebook nicknames, pet forms, phrases, and
  Western or Turkish names written in Arabic script were removed by hand (`scripts/curation/`). Kurdish names
  are kept because they are native to Iraq.
- **Iraqi romanisation** uses the spelling Iraqis themselves use most often in the same dataset
  (Haider, Zahraa, Al-Jubouri), matched to the Arabic consonant skeleton.

### Why there are fewer Iraqi surnames
Iraqi surnames are usually a father's or grandfather's given name, or a tribal or place name (*nisba*,
e.g. Al-Tamimi, Al-Basrawi). The Iraqi list holds every clean *nisba* found in the data (1,433) plus every
male given name, which can serve as a surname (705). The public data has no larger pool of genuine,
distinct Iraqi surnames.

## Rebuilding the data
```sh
python -m venv venv && venv/bin/pip install -r scripts/requirements.txt
SP=$(venv/bin/python -c "import site;print(site.getsitepackages()[0])")
venv/bin/python scripts/build_british.py "$SP" build
venv/bin/python scripts/build_iraqi.py "$SP" build
python scripts/export_js.py build data
```
