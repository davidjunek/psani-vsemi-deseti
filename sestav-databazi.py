"""Sestaví databaze.js: 1000 normostran (1,8 milionu znaků) různých českých vět a slova z nich.

Zdroje se stahují ručně do zaloha/zdroje-textu:
  https://downloads.tatoeba.org/exports/per_language/ces/ces_sentences.tsv.bz2
  https://dumps.wikimedia.org/cswikisource/latest/cswikisource-latest-pages-articles.xml.bz2
Spuštění: python sestav-databazi.py
"""
import bz2, collections, html, random, re
from pathlib import Path

SLOZKA = Path(__file__).parent
ZDROJE = SLOZKA / 'zaloha' / 'zdroje-textu'
CIL = 1000 * 1800
random.seed(1)

PISMENA = 'a-záčďéěíňóřšťúůýž'
VELKA = 'A-ZÁČĎÉÍŇÓŘŠŤÚÝŽ'
VETA = re.compile(rf'[{VELKA}][{PISMENA}{VELKA}0-9 ,.!?:;\-]+[.!?]')
# Do tréninku nepatří vulgarity, násilí ani sex. Kořeny se hledají od začátku slova.
NEVHODNE = re.compile(r'\b(?:\w{0,3}(?:kurv|píč|mrd|jeb|šuk|sra[čln]|hovn|prdel)|hajzl|debil|kret[ée]n|idiot|blb|svin|děvk|čur|prs[ay]\b|prso|penis|vagín|orgas|sex|porn|znásil|nah[áéý]\b|nah[oa]t|zabi|zabí|vražd|vrah|zavražd|mrtv|sebevra|oběs|podřez|zastřel|střel|krvav|krev|krve|mučen|muči|nacis|hitler|stalin|teror|bomb|drog|heroin|kokain|cigán|negr|negř|žid(?:a|é|ů|ovsk\w*)\b|muslim|otrok|poprav|umřel|umřít|zemřel|zemřít|rakovin)', re.I)

# Starší čeština z Wikizdrojů, kterou slovník nezachytí.
ZASTARALE = re.compile(r'\b(?:jest|není-li|nejsouc|jsouc|jsa|byv|pročež|poněvadž|leč|neb|nebť|toť|tuť|aj|ach|jenž|jež|jejž|jimž|jichž|jehož|jejíž|kterak|všeck\w*|všechen|dí|dím|pravil\w*|zdaž|arci|ovšem|tedy|hle|vy byste|léta|syne|pane|paní|velmi se|by[lt]\w? by\w*|by[lt]\w? \w+l\w?)\b', re.I)

JMENA = ['Filip', 'Martin', 'Adam', 'Jakub', 'David', 'Robert', 'Roman', 'Libor', 'Kamil', 'Michal', 'Radim', 'Daniel', 'Richard', 'Ivan', 'Jan', 'Milan', 'Zdeněk', 'Dominik', 'Patrik']
KONCOVKY = ['', 'a', 'ovi', 'em', 'ův', 'ova', 'ovo', 'ovu', 'ovy', 'ově', 'ových', 'ovým', 'ovými', 'ové', 'ou']


def prejmenuj(v):
    """Tatoeba skoro pořád mluví o Tomovi. Jméno se vymění za jiné se stejným skloňováním."""
    if not re.search(r'\bTom', v):
        return v
    jmeno = random.choice(JMENA)
    kmen = 'Zdeňk' if jmeno == 'Zdeněk' else jmeno
    v = re.sub(rf'\bTom({"|".join(sorted(KONCOVKY, key=len, reverse=True))})\b', lambda m: kmen + m[1] if m[1] else jmeno, v)
    return None if re.search(r'\bTom', v) else v


class Vyber:
    """Přijme větu, jen když se nepodobá dřívějším: stejná trojice slov smí být v databázi nejvýš dvakrát."""

    def __init__(self):
        self.vety, self.znaku = [], 0
        self.trojice, self.zacatky, self.mnoziny = collections.Counter(), collections.Counter(), set()

    def pridej(self, v):
        s = re.findall(r'\w+', v.lower())
        trojice, mnozina = list(zip(s, s[1:], s[2:])), frozenset(s)
        if len(s) < 4 or mnozina in self.mnoziny or any(self.trojice[t] >= 2 for t in trojice) or self.zacatky[tuple(s[:2])] >= 25:
            return
        self.mnoziny.add(mnozina)
        self.trojice.update(trojice)
        self.zacatky[tuple(s[:2])] += 1
        self.vety.append(v)
        self.znaku += len(v)


def v_poradku(v):
    return 24 <= len(v) <= 160 and VETA.fullmatch(v) and not NEVHODNE.search(v) and '  ' not in v and not re.search(rf'[{VELKA}]{{2}}|[,.!?:;]{{2}}|\d{{5}}|\bMar(?:y|iin)', v)


def tatoeba():
    with bz2.open(ZDROJE / 'ces_sentences.tsv.bz2', 'rt', encoding='utf-8') as f:
        vety = [re.sub('[„“"]', '', r.rstrip('\n').split('\t')[2]).replace('…', '.').strip() for r in f]
    random.shuffle(vety)
    return vety


def wikizdroje():
    """Věty z beletrie. Zbytek značek wiki neprojde přes VETA."""
    hlavni = False
    with bz2.open(ZDROJE / 'cswikisource-latest-pages-articles.xml.bz2', 'rt', encoding='utf-8') as f:
        for r in f:
            if '<ns>' in r:
                hlavni = '<ns>0</ns>' in r
            if hlavni and len(r) > 200 and '|' not in r:
                r = re.sub(r"'{2,}|</?[a-z][^>]*>|[„“»«\"]", '', html.unescape(r)).replace('—', '-').replace('–', '-').strip()
                yield from re.split(rf'(?<=[.!?]) +(?=[{VELKA}])', r)


def main():
    syrove = [v for v in map(prejmenuj, tatoeba()) if v]
    # Slovník dnešní češtiny: z Wikizdrojů projdou jen věty z běžných slov, ne starý pravopis.
    znama = {s for v in syrove for s in re.findall(rf'\b[{PISMENA}]+\b', v)}
    vyber = Vyber()
    for v in syrove:
        if v_poradku(v):
            vyber.pridej(v)
    z_tatoeby = len(vyber.vety)
    print('Tatoeba', z_tatoeby, 'vět', round(vyber.znaku / 1800), 'normostran')
    if vyber.znaku < CIL:
        for v in wikizdroje():
            if len(v) >= 40 and v_poradku(v) and not re.search(r'\d', v) and not ZASTARALE.search(v) and all(s in znama for s in re.findall(r'\w+', v[0].lower() + v[1:])):
                vyber.pridej(v)
                if vyber.znaku >= CIL:
                    break
    print('Wikizdroje', len(vyber.vety) - z_tatoeby, 'vět, celkem', round(vyber.znaku / 1800, 1), 'normostran')
    vety = vyber.vety
    random.shuffle(vety)
    pocty = collections.Counter(s for v in vety for s in set(re.findall(rf'(?<![\w-])[{PISMENA}]{{2,}}(?![\w-])', v)))
    slova = [s for s, n in pocty.most_common() if n >= 2 and len(s) <= 14]
    print('Slov', len(slova))
    hlavicka = ('// Vytváří sestav-databazi.py. Pořadí vět neměnit, aplikace si podle něj pamatuje přečtené.\n'
                '// Věty: Tatoeba (https://tatoeba.org, CC BY 2.0 FR) a české Wikizdroje (https://cs.wikisource.org, CC BY-SA 4.0). Vybráno, zbaveno uvozovek, jména změněna.\n')
    (SLOZKA / 'databaze.js').write_text(hlavicka + 'window.DATABAZE = {\nslova: `' + ' '.join(slova) + '`,\nvety: `' + '\n'.join(vety) + '`,\n};\n', encoding='utf-8', newline='\n')


main()
