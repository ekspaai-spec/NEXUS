import re
from functools import lru_cache


TOKEN_PATTERN = re.compile(r"[\w]+", re.UNICODE)

DIACRITIC_TABLE = str.maketrans("çğıöşüâîÇĞİÖŞÜ", "cgiosuaiCGIOSU")

STOPWORDS = frozenset(
    {
        "ve", "veya", "ile", "icin", "gibi", "daha", "cok", "bir", "bu",
        "su", "da", "de", "mi", "mi", "olan", "olarak", "the",
    }
)


def tokenize(text: str) -> list[str]:
    text = text.lower().replace("\u0307", "").translate(DIACRITIC_TABLE)
    tokens = []
    for raw in TOKEN_PATTERN.findall(text):
        token = raw.strip("._")
        if not token or token in STOPWORDS:
            continue
        tokens.append(token)
    return tokens


@lru_cache(maxsize=4096)
def stem(token: str) -> str:
    suffixes = (
        "larındaki", "lerindeki", "larından", "lerinden", "laşması", "leştirme",
        "landırma", "landırması", "lendirmede", "lendirmesi", "landırıyor",
        "dirmesi", "dırması", "ları", "leri", "ların", "lerin", "tır", "dir",
        "ması", "mesi", "dışı", "değil", "dan", "den", "nin", "nın", "ın",
        "ın", "yle", "yla", "de", "da", "te", "ta", "ne", "na", "li", "lı",
        "lu", "lü", "si", "sı", "su", "sü",
    )
    for suffix in suffixes:
        if len(token) > 6 and token.endswith(suffix):
            return stem(token[: -len(suffix)])
    if len(token) > 4 and token.endswith("lar"):
        return token[:-3]
    if len(token) > 4 and token.endswith("ler"):
        return token[:-3]
    return token


def analyze(text: str) -> list[str]:
    return [stem(token) for token in tokenize(text)]


def normalize_text(text: str) -> str:
    return text.lower().replace("\u0307", "").translate(DIACRITIC_TABLE)
