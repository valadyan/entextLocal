from .models import TableMode, WordGroup


SIMPLEMMA_LANGUAGES = {
    "cat": "ca", "ces": "cs", "deu": "de", "ell": "el", "fra": "fr",
    "ita": "it", "nld": "nl", "pol": "pl", "spa": "es", "swe": "sv",
}


class LemmaResolver:
    def __init__(self):
        self._candidate_cache = {}
        self._canonical_cache = {}

    def candidates(self, word, source_language="eng"):
        word = word.lower()
        key = (source_language, word)
        if key in self._candidate_cache:
            return self._candidate_cache[key]
        if source_language == "eng":
            from lemminflect import getLemma

            candidates = []
            for upos in ("NOUN", "VERB", "ADJ", "ADV"):
                candidates.extend(getLemma(word, upos=upos))
            result = tuple(dict.fromkeys(candidate.lower() for candidate in candidates))
        else:
            language = SIMPLEMMA_LANGUAGES.get(source_language)
            if not language:
                result = ()
            else:
                from simplemma import lemmatize

                result = (lemmatize(word, lang=language).lower(),)
        self._candidate_cache[key] = result
        return result

    def canonical(self, word, source_language="eng"):
        word = word.lower()
        key = (source_language, word)
        if key in self._canonical_cache:
            return self._canonical_cache[key]
        candidates = self.candidates(word, source_language)
        if not candidates:
            result = word
        elif source_language != "eng":
            result = candidates[0]
        else:
            stable = []
            for candidate in candidates:
                if set(self.candidates(candidate, source_language)) == {candidate}:
                    stable.append(candidate)
            result = stable[0] if stable else word
        self._canonical_cache[key] = result
        return result

    def clear(self):
        self._candidate_cache.clear()
        self._canonical_cache.clear()


class WordFormGrouper:
    def __init__(self, resolver=None):
        self.resolver = resolver or LemmaResolver()

    def groups(self, counts, source_language="eng", mode=TableMode.WORDS.value):
        grouped = mode == TableMode.GROUPED.value
        buckets = {}
        for word, count in counts.items():
            lemma = self.resolver.canonical(word, source_language) if grouped else word
            prefix = "lemma" if grouped else "word"
            key = f"{prefix}:{lemma}"
            if key not in buckets:
                buckets[key] = {"representative": lemma, "forms": [], "count": 0}
            buckets[key]["forms"].append(word)
            buckets[key]["count"] += count
        result = []
        for key, bucket in buckets.items():
            forms = tuple(sorted(bucket["forms"]))
            representative = bucket["representative"]
            if representative not in forms and not grouped:
                representative = forms[0]
            result.append(WordGroup(
                key=key,
                representative=representative,
                forms=forms,
                count=bucket["count"],
                grouped=grouped,
            ))
        return result

    def prepare(self, words, source_language="eng", progress=None):
        words = list(words)
        for index, word in enumerate(words, 1):
            self.resolver.canonical(word, source_language)
            if progress and (index % 25 == 0 or index == len(words)):
                progress("Grouping word forms", 100 * index / max(1, len(words)))

    def clear(self):
        self.resolver.clear()
