import re


TOKEN_RE = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
DIGIT_RE = re.compile(r"\d")
WORD_CHAR_RE = re.compile(r"(?:[^\W\d_]|-)")


def extract_words(text):
    words = []
    for match in TOKEN_RE.finditer(text):
        token = match.group(0)
        if not DIGIT_RE.search(token):
            words.append(token.lower())
    return words
