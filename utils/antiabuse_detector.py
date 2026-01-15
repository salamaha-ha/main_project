"""
Умный детектор хамства с защитой от ложных срабатываний
"""
import re


# 1) Словари/паттерны
RE_BAD = re.compile(
    r"(\bдурак\w*|\bидиот\w*|\bтуп(ой|ица|иц)\w*|\bмраз\w*|\bскотин\w*|"
    r"\bгандон\w*|\bкозлин\w*|\bчмо\w*|\bуеб\w*|\bхуй\w*|\bпизд\w*|"
    r"\bебан\w*|\bнах(ер|уй)\w*|\bсучк?\w*|\bубог\w*|\bдебил\w*|\bбля\w*)",
    re.IGNORECASE
)

RE_DIRECTIVE = re.compile(
    r"\b(заткнись|пош[её]л|иди(те)?\s+(нах|к\s*ч|в\s*жоп)|свали|отвали|"
    r"молчи|заткни|катись|вали)\b", re.IGNORECASE
)

RE_ADDRESS = re.compile(r"\b(ты|вы|бот|техподдержк\w*|админ)\b", re.IGNORECASE)
RE_NEGATION = re.compile(r"\bне\s+(дурак|идиот|туп(ой|ица)|мразь|скотина)\b", re.IGNORECASE)
RE_QUOTE = re.compile(r"(«.*?»|\".*?\"|\bцитат[аеы]\b|\bон\s+сказал[аи]?\b)", re.IGNORECASE)

# лёгкая маскировка типа n@x, n-a-h и т.п.
RE_OBF = re.compile(r"н[\W_]*а[\W_]*х", re.IGNORECASE)


def score_abuse(text: str) -> int:
    """
    Подсчитывает баллы хамства в тексте.
    
    Скоринг:
    +2 балла: мат/брань из словаря
    +2 балла: директива/императив
    +2 балла: адресность (ты/вы/бот)
    -2 балла: цитирование
    -1 балл: отрицание
    
    Returns:
        int: баллы хамства (0 или выше)
    """
    if not text:
        return 0
    s = text.strip()

    score = 0
    if RE_BAD.search(s) or RE_OBF.search(s):
        score += 2
    if RE_DIRECTIVE.search(s):
        score += 2
    if RE_ADDRESS.search(s):
        score += 2

    # анти-фолс-позитивы:
    if RE_QUOTE.search(s):
        score -= 2
    if RE_NEGATION.search(s):
        score -= 1

    # нормируем
    return max(0, score)


def classify_abuse(text: str) -> str:
    """
    Классифицирует текст по уровню хамства.
    
    Returns:
        str: "severe" (явное), "mild" (вероятное), "clean" (чисто)
    """
    sc = score_abuse(text)
    if sc >= 3:
        return "severe"   # явное хамство
    if sc >= 2:
        return "mild"     # вероятное хамство
    return "clean"

