"""Nettoyage du texte brut : en-tetes/pieds de page repetes, numeros de page, cesures."""
import re
from collections import Counter
from math import ceil

_PAGE_NUM = re.compile(r"^(page\s*)?\d+(\s*(/|sur)\s*\d+)?$", re.I)
_PAGE_SUFFIX = re.compile(r"\s*[-|]?\s*page\s*\d+(\s*(/|sur)\s*\d+)?\s*$|\s*\d+\s*/\s*\d+\s*$", re.I)


def _key(line: str) -> str:
    """Cle de comparaison : ignore le numero de page en fin de ligne ("... Page 3/12")."""
    return _PAGE_SUFFIX.sub("", line.strip().lower())


def clean_pages(pages: list[str]) -> str:
    n = len(pages)
    split = [[ln.strip() for ln in p.splitlines()] for p in pages]

    counts: Counter = Counter()
    for lines in split:
        for k in {_key(ln) for ln in lines if ln}:
            counts[k] += 1
    threshold = max(2, ceil(0.5 * n))
    repeated = {k for k, c in counts.items() if c >= threshold and len(k) <= 100}

    out = []
    for lines in split:
        kept = [ln for ln in lines if not (ln and (_PAGE_NUM.match(ln) or _key(ln) in repeated))]
        out.append("\n".join(kept))

    text = "\n\n".join(out)
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)   # mots coupes en fin de ligne
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
