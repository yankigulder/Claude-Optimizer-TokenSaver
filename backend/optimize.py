import re
from llmlingua import PromptCompressor
from deep_translator import GoogleTranslator

_compressor: PromptCompressor | None = None

TURKISH_CHARS = set("çÇğĞıİöÖşŞüÜ")
TURKISH_WORDS = {
    "lütfen", "mısın", "misin", "musun", "müsün", "acaba", "şunu", "bunu",
    "dosyayı", "kodu", "düzeltir", "yapabilir", "olur", "misiniz", "eder",
    "bakabilir", "yardım", "istiyorum", "lazım", "gerekiyor", "neden",
}


def _get_compressor() -> PromptCompressor:
    global _compressor
    if _compressor is None:
        _compressor = PromptCompressor(
            model_name="microsoft/llmlingua-2-xlm-roberta-large-meetingbank",
            use_llmlingua2=True,
            device_map="cpu",
        )
    return _compressor


def _is_turkish(text: str) -> bool:
    if any(c in TURKISH_CHARS for c in text):
        return True
    words = set(text.lower().split())
    return bool(words & TURKISH_WORDS)


def _translate_to_english(text: str) -> str:
    try:
        return GoogleTranslator(source="tr", target="en").translate(text)
    except Exception:
        return text


IMPLICIT_CONTEXT = [
    r"\bas an ai(?: language model)?\b",
    r"\bas you know\b",
    r"\bin the context of(?: programming)?\b",
    r"\bfor your information\b",
    r"\bit is worth noting that\b",
    r"\bif you don't mind\b",
    r"\bi hope this makes sense\b",
    r"\bfeel free to\b",
    r"\bdon't hesitate to\b",
]

FILLERS = [
    r"\bplease\b", r"\bkindly\b", r"\bcould you\b", r"\bwould you\b",
    r"\bcan you\b", r"\bi was wondering if\b", r"\bi would like you to\b",
    r"\bi want you to\b", r"\bi need you to\b", r"\bjust\b",
    r"\bbasically\b", r"\bactually\b", r"\bsimply\b",
]

SYMBOLS: list[tuple[str, str]] = [
    (r"\bresults? in\b", "→"),
    (r"\bleads? to\b", "→"),
    (r"\bis equal to\b", "="),
    (r"\band also\b", "&"),
    (r"\bas well as\b", "&"),
    (r"\bfor example\b", "e.g."),
    (r"\bfor instance\b", "e.g."),
    (r"\bthat is\b", "i.e."),
    (r"\bauthentication\b", "auth"),
    (r"\bauthorization\b", "authz"),
    (r"\bdatabase\b", "db"),
    (r"\bconfiguration\b", "config"),
    (r"\benvironment\b", "env"),
    (r"\bparameter\b", "param"),
    (r"\bparameters\b", "params"),
    (r"\bfunction\b", "fn"),
    (r"\berror\b", "err"),
    (r"\brepository\b", "repo"),
    (r"\bapplication\b", "app"),
    (r"\bdirectory\b", "dir"),
    (r"\bmessage\b", "msg"),
    (r"\brequest\b", "req"),
    (r"\bresponse\b", "res"),
    (r"\bmaximum\b", "max"),
    (r"\bminimum\b", "min"),
]


def _minify(text: str) -> str:
    result = text

    for pattern in IMPLICIT_CONTEXT:
        result = re.sub(pattern, "", result, flags=re.IGNORECASE)

    for pattern in FILLERS:
        result = re.sub(pattern, "", result, flags=re.IGNORECASE)

    for pattern, replacement in SYMBOLS:
        result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)

    return re.sub(r"\s{2,}", " ", result).strip()


def _count_tokens(text: str) -> int:
    return max(1, len(text.split()))


def optimize_prompt(prompt: str) -> dict:
    original_tokens = _count_tokens(prompt)

    text = prompt
    if _is_turkish(text):
        text = _translate_to_english(text)

    text = _minify(text)

    try:
        compressor = _get_compressor()
        result = compressor.compress_prompt(
            text,
            rate=0.5,
            force_tokens=["\n", "fix", "add", "remove", "update", "create", "delete", "check", "why", "how"],
        )
        compressed: str = result["compressed_prompt"]
    except Exception:
        compressed = text

    optimized_tokens = _count_tokens(compressed)
    saved = original_tokens - optimized_tokens
    percent = round((saved / original_tokens) * 100) if original_tokens > 0 else 0

    return {
        "original": prompt,
        "original_tokens": original_tokens,
        "optimized": compressed,
        "optimized_tokens": optimized_tokens,
        "saved": saved,
        "percent": percent,
    }
