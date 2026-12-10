"""Content masking (VM lang/xstory_split.py, lang/v4/gpu_v4.py prep; tag split as in lang/v4/maskfix_v4.py).

spaCy en_core_web_sm tags every token. Content words are NOUN, PROPN, VERB, ADJ, ADV and NUM.
  plain text: content_spans = character spans of the content words (a token of the scorer is a content token if it
              overlaps one).
  masked text: every content word replaced by its tag in capitals ("the old keeper climbed" -> "the ADJ NOUN VERB");
              tag_spans = character spans of the tags in the masked text. Tags are located as spans, not by matching
              token strings: Gemma splits " NOUN", " PROPN", " VERB" and " ADJ" into two pieces, which a string match
              would miss. Texture = function words and punctuation = tokens outside tag_spans.
Contribution boundaries (character spans in the plain text) are carried over to the masked text.
Robustness variant (content_pos=CONTENT_PRON, flag --mask-pron in scripts 01 and 04): pronouns also count as content.
They point at the characters ("she", "they", "his"), so a shared texture that survives without them is less likely
to be hidden content.
"""
CONTENT = {"NOUN", "PROPN", "VERB", "ADJ", "ADV", "NUM"}
CONTENT_PRON = CONTENT | {"PRON"}
_nlp = None


def nlp():
    global _nlp
    if _nlp is None:
        import spacy
        _nlp = spacy.load("en_core_web_sm", disable=["ner", "parser", "lemmatizer"])
    return _nlp


def mask(texts, bounds=None, batch_size=64, content_pos=CONTENT):
    """texts: list of str; bounds: optional list (per text) of [(start, end), ...] contribution spans;
    content_pos: the POS tags that count as content (CONTENT, or CONTENT_PRON for the pronoun variant).
    Returns one dict per text: masked, content_spans, tag_spans, masked_bounds (None without bounds)."""
    out = []
    for i, doc in enumerate(nlp().pipe(texts, batch_size=batch_size)):
        parts, content, tags, pos, starts = [], [], [], 0, []
        for t in doc:
            starts.append((t.idx, pos))                       # original offset -> masked offset of each token
            if t.pos_ in content_pos:
                content.append((t.idx, t.idx + len(t.text))); tags.append((pos, pos + len(t.pos_))); s = t.pos_
            else:
                s = t.text
            parts.append(s + t.whitespace_); pos += len(s) + len(t.whitespace_)
        mb = None
        if bounds is not None:
            mb = []
            for a, b in bounds[i]:
                inside = [m for o, m in starts if a <= o < b]
                after = [m for o, m in starts if o >= b]
                mb.append((inside[0], after[0] if after else pos) if inside else (pos, pos))
        out.append(dict(masked="".join(parts), content_spans=content, tag_spans=tags, masked_bounds=mb))
    return out


def overlaps(offsets, spans):
    """For each token (start, end): does it overlap any span?"""
    import numpy as np
    return np.array([any(o0 < e and o1 > s for s, e in spans) for o0, o1 in offsets], bool)


def which(offsets, bounds):
    """For each token: index of the contribution its last character falls in, or -1. Bounds are contiguous
    ([start_i, start_i+1)), so a token that carries the joining space ("_word") goes with the word's contribution."""
    import numpy as np
    return np.array([next((c for c, (a, b) in enumerate(bounds) if a <= o1 - 1 < b), -1) for _, o1 in offsets], int)
