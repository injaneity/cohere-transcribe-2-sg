"""Text normalizers and IMDA NSC annotation extractors for Singaporean ASR eval.

Implements dual normalization so every benchmark reports BOTH:
1. CohereStandardNormalizer — mirrors Cohere Transcribe 2.0 Appendix D
   (Whisper EnglishTextNormalizer + Open ASR Leaderboard conventions).
2. SinglishTextNormalizer — fixes documented biases on Singaporean English / Singlish:
   - Unwraps IMDA NSC spoken discourse particles ([lah], [ah], [mah], ...) instead of
     silently deleting them via Whisper's bracket-stripping regex.
   - Unwraps local/code-switched word tags (#sambal#, !walao!) and cleans speaker tags.
   - Preserves CJK (Mandarin) and Tamil Unicode characters for Mixed Error Rate (MER).
   - Canonicalizes British/SG <-> US and unambiguous Singlish orthographic variants.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Literal

try:
    from whisper_normalizer.english import EnglishTextNormalizer as _WhisperEnglishNormalizer
except Exception:
    _WhisperEnglishNormalizer = None


# IMDA NSC non-speech / metadata markers that should NEVER be scored as spoken words.
NON_SPEECH_BRACKET_TAGS = {
    "laughter", "laugh", "laughs", "laughing",
    "noise", "background", "bg", "static", "mic",
    "crosstalk", "overlap", "overlapping",
    "music", "singing", "cough", "coughing", "sneeze",
    "breath", "breathing", "inhale", "exhale", "sigh", "gasp",
    "silence", "pause", "beep", "ring", "ringing", "click",
    "unintelligible", "inaudible", "unclear", "unknown", "unk",
    "applause", "clapping", "chuckle", "giggle", "snicker",
    "throat", "clearing", "sniff", "snort", "yawn", "lipsmack",
    "spk", "non-speech", "nonspeech", "fil", "int", "sta", "ppo", "ppu",
}

# Known Singlish discourse particles & common spoken vocal particles in IMDA NSC [tag] markup.
SINGLISH_PARTICLES = {
    "lah", "la", "leh", "le", "lor", "lo", "mah", "ma", "meh",
    "hor", "hah", "ha", "ah", "ar", "orh", "or", "oh", "sia", "siah",
    "wah", "wa", "wei", "eh", "ey", "oi", "ya", "yah", "nah", "na",
    "bo", "liao", "one", "can",
}

# Spoken hesitation fillers in IMDA NSC (...) markup.
HESITATION_FILLERS = {
    "uh", "um", "umm", "er", "err", "erm", "ah", "ahh", "eh", "hm", "hmm",
    "mm", "mmm", "mhm", "mmhmm", "uhhuh", "uh-huh", "huh", "oh",
}

# Singlish-safe spelling canonicalization (British/SG <-> US + unambiguous Singlish variants).
# Deliberately excludes ambiguous mappings (e.g., "la" could be "L.A." in general English,
# so particle-specific canonicalization is only applied where safe or in particle recall).
SG_SPELLING_MAP = {
    # British / Singapore English -> canonical form
    "metres": "meters",
    "metre": "meter",
    "kilometres": "kilometers",
    "kilometre": "kilometer",
    "centimetres": "centimeters",
    "centimetre": "centimeter",
    "litres": "liters",
    "litre": "liter",
    "centres": "centers",
    "centre": "center",
    "theatres": "theaters",
    "theatre": "theater",
    "colours": "colors",
    "colour": "color",
    "coloured": "colored",
    "colourful": "colorful",
    "favours": "favors",
    "favour": "favor",
    "favourite": "favorite",
    "favourites": "favorites",
    "flavours": "flavors",
    "flavour": "flavor",
    "behaviours": "behaviors",
    "behaviour": "behavior",
    "neighbours": "neighbors",
    "neighbour": "neighbor",
    "neighbourhood": "neighborhood",
    "honour": "honor",
    "humour": "humor",
    "labour": "labor",
    "rumour": "rumor",
    "programmes": "programs",
    "programme": "program",
    "organise": "organize",
    "organised": "organized",
    "organising": "organizing",
    "organisation": "organization",
    "realise": "realize",
    "realised": "realized",
    "realising": "realizing",
    "recognise": "recognize",
    "recognised": "recognized",
    "apologise": "apologize",
    "categorise": "categorize",
    "customise": "customize",
    "minimise": "minimize",
    "maximise": "maximize",
    "prioritise": "prioritize",
    "specialise": "specialize",
    "travelling": "traveling",
    "travelled": "traveled",
    "traveller": "traveler",
    "cancelled": "canceled",
    "cancelling": "canceling",
    "modelling": "modeling",
    "modelled": "modeled",
    "grey": "gray",
    "cheque": "check",
    "cheques": "checks",
    "tyre": "tire",
    "tyres": "tires",
    "defence": "defense",
    "offence": "offense",
    "licence": "license",
    "practise": "practice",
    "catalogue": "catalog",
    "dialogue": "dialog",
    "enquiry": "inquiry",
    "enquire": "inquire",
    "enquiries": "inquiries",
    "jewellery": "jewelry",
    "pyjamas": "pajamas",
    "aeroplane": "airplane",
    "aluminium": "aluminum",
    "ageing": "aging",
    "judgement": "judgment",
    "acknowledgement": "acknowledgment",
    "fulfil": "fulfill",
    "enrol": "enroll",
    "enrolment": "enrollment",
    "skilful": "skillful",
    "wilful": "willful",
    "instalment": "installment",
    "counselling": "counseling",
    "counsellor": "counselor",
    "labelled": "labeled",
    "labelling": "labeling",
    "signalling": "signaling",
    # Colloquial / Singlish spelling equivalences
    "yeap": "yep",
    "yah": "yeah",
    "ya": "yeah",
    "ok": "okay",
    "alright": "all right",
    "walau": "walao",
    "wahlao": "walao",
    "leow": "liao",
    "tapao": "tapau",
    "dabao": "tapau",
    "siah": "sia",
    "orh": "oh",
    "cos": "because",
    "cuz": "because",
    "gonna": "going to",
    "wanna": "want to",
    "gotta": "got to",
    "kinda": "kind of",
    "sorta": "sort of",
    "dunno": "do not know",
    "lemme": "let me",
    "gimme": "give me",
}

PARTICLE_CANONICAL_MAP = {
    "la": "lah",
    "lah": "lah",
    "le": "leh",
    "leh": "leh",
    "lo": "lor",
    "lor": "lor",
    "ma": "mah",
    "mah": "mah",
    "meh": "meh",
    "hor": "hor",
    "ah": "ah",
    "ar": "ah",
    "hah": "ah",
    "orh": "oh",
    "or": "oh",
    "oh": "oh",
    "sia": "sia",
    "siah": "sia",
    "wah": "wah",
    "wa": "wah",
}

# Common English contractions for parity with Whisper normalizer
CONTRACTIONS = {
    "i'm": "i am",
    "you're": "you are",
    "he's": "he is",
    "she's": "she is",
    "it's": "it is",
    "we're": "we are",
    "they're": "they are",
    "that's": "that is",
    "there's": "there is",
    "here's": "here is",
    "what's": "what is",
    "who's": "who is",
    "where's": "where is",
    "let's": "let us",
    "i've": "i have",
    "you've": "you have",
    "we've": "we have",
    "they've": "they have",
    "i'll": "i will",
    "you'll": "you will",
    "he'll": "he will",
    "she'll": "she will",
    "it'll": "it will",
    "we'll": "we will",
    "they'll": "they will",
    "i'd": "i would",
    "you'd": "you would",
    "he'd": "he would",
    "she'd": "she would",
    "we'd": "we would",
    "they'd": "they would",
    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",
    "haven't": "have not",
    "hasn't": "has not",
    "hadn't": "had not",
    "won't": "will not",
    "wouldn't": "would not",
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "can't": "cannot",
    "couldn't": "could not",
    "shouldn't": "should not",
    "mustn't": "must not",
    "ain't": "is not",
}

_SPEAKER_TAG_RE = re.compile(r"<\s*speaker\s*\d*\s*>\s*:?", re.IGNORECASE)
_ANGLE_TAG_RE = re.compile(r"<[^>]+>")
_BRACKET_TAG_RE = re.compile(r"\[([^\[\]]+)\]")
_PAREN_TAG_RE = re.compile(r"\(([^()]+)\)")
_HASH_TERM_RE = re.compile(r"#([^#]+)#")
_BANG_TERM_RE = re.compile(r"!([^!]+)!")
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3400-\u4dbf\uf900-\ufaff]")
_TAMIL_RE = re.compile(r"[\u0b80-\u0bff]")
_NON_LATIN_LETTER_RE = re.compile(r"[^\x00-\x7f]")


@dataclass
class NSCAnnotations:
    """Ground-truth linguistic markers extracted from raw IMDA NSC transcripts."""

    particles: list[str]
    local_terms: list[str]
    fillers: list[str]
    has_cjk: bool
    has_tamil: bool
    has_speaker_turns: bool


def extract_nsc_annotations(raw_text: str, extract_capitalized_entities: bool = False) -> NSCAnnotations:
    """Extract ground-truth Singlish particles, local/CS terms, and script flags from raw NSC text.

    In IMDA NSC / MERaLiON MNSC:
      - [token] marks discourse particles (e.g. [lah], [ah], [mah], [orh]) or non-speech tags
      - #term# marks local / foreign / code-switched terms (e.g. #ikan bilis sambal#, #liao#, #Chou#)
      - !term! marks local interjections (e.g. !walao!)
      - (token) marks hesitation fillers (e.g. (uh), (um), (mm), (err))
      - On Part 2 (entity-rich read speech), local proper nouns appear capitalized mid-sentence
        (e.g. "how far away is Lengkong Satu from here").
    """
    particles: list[str] = []
    for m in _BRACKET_TAG_RE.finditer(raw_text):
        inner = m.group(1).strip().lower()
        if not inner or inner in NON_SPEECH_BRACKET_TAGS:
            continue
        # Only count single/short spoken discourse particles
        if len(inner.split()) <= 2 and not any(ch.isdigit() for ch in inner):
            particles.append(PARTICLE_CANONICAL_MAP.get(inner, inner))

    local_terms: list[str] = []
    for rx in (_HASH_TERM_RE, _BANG_TERM_RE):
        for m in rx.finditer(raw_text):
            term = m.group(1).strip()
            if term:
                local_terms.append(term.lower())

    if extract_capitalized_entities and not local_terms:
        # Part 2 has clean read sentences where local place/food/entity names are Title-Cased.
        # Skip sentence-initial token and all-caps boilerplate words.
        cleaned = _SPEAKER_TAG_RE.sub(" ", raw_text)
        tokens = re.findall(r"[A-Za-z][A-Za-z'-]*", cleaned)
        # Skip sentences that are mostly Title Case (e.g. >75% capitalized in >=4-word tails) to avoid false positives.
        non_initial = tokens[1:]
        cap_tokens = [t for t in non_initial if t[0].isupper() and not t.isupper() and t != "I"]
        if non_initial and not (len(non_initial) >= 4 and len(cap_tokens) / len(non_initial) > 0.75):
            # Group contiguous capitalized tokens into multi-word entities (e.g., "Lengkong Satu")
            entity_buf: list[str] = []
            for tok in non_initial:
                if tok[0].isupper() and not tok.isupper() and tok != "I":
                    entity_buf.append(tok.lower())
                else:
                    if entity_buf:
                        local_terms.append(" ".join(entity_buf))
                        entity_buf = []
            if entity_buf:
                local_terms.append(" ".join(entity_buf))

    fillers: list[str] = []
    for m in _PAREN_TAG_RE.finditer(raw_text):
        inner = m.group(1).strip().lower()
        if inner and inner not in NON_SPEECH_BRACKET_TAGS:
            fillers.append(inner)

    return NSCAnnotations(
        particles=particles,
        local_terms=local_terms,
        fillers=fillers,
        has_cjk=bool(_CJK_RE.search(raw_text)),
        has_tamil=bool(_TAMIL_RE.search(raw_text)),
        has_speaker_turns=bool(_SPEAKER_TAG_RE.search(raw_text)),
    )


def strip_speaker_tags(text: str) -> str:
    """Remove <Speaker1>: / <Speaker2>: turn labels from MNSC dialogue references."""
    return _SPEAKER_TAG_RE.sub(" ", text)


class CohereStandardNormalizer:
    """Replicates Cohere Transcribe 2.0 Appendix D English normalizer.

    Uses Whisper's EnglishTextNormalizer (as adopted by the Hugging Face Open ASR
    Leaderboard). Note: when applied directly to IMDA NSC references, its bracket
    regex `[...]` silently deletes Singlish discourse particles like `[lah]`!
    We preserve this exact behavior in `cohere_standard` mode so we can quantify
    that normalization distortion empirically against `singlish_aware`.
    """

    def __init__(self, strip_speakers: bool = True):
        self.strip_speakers = strip_speakers
        self._whisper = _WhisperEnglishNormalizer() if _WhisperEnglishNormalizer else None

    def __call__(self, text: str) -> str:
        s = text
        if self.strip_speakers:
            s = strip_speaker_tags(s)
        if self._whisper is not None:
            return self._whisper(s)
        # Fallback approximation if whisper-normalizer isn't installed
        s = unicodedata.normalize("NFKC", s).lower()
        s = re.sub(r"[<\[][^>\]]*[>\]]", " ", s)
        s = re.sub(r"\([^)]*\)", " ", s)
        s = re.sub(r"[^\w\s']", " ", s)
        s = re.sub(r"\s+", " ", s).strip()
        return s


class SinglishTextNormalizer:
    """Singlish- and code-switching-aware text normalizer.

    Improvements over Whisper/Open-ASR EnglishTextNormalizer:
      1. Preserves spoken IMDA discourse particles `[lah]` -> `lah` instead of deleting them.
      2. Unwraps `#local term#` and `!walao!` markers and cleans truncated `word~` markers.
      3. Preserves CJK (Mandarin) and Tamil Unicode characters without stripping non-ASCII.
      4. Respects transcript mode: `verbatim` keeps fillers `(uh)` -> `uh`; `clean` drops them.
      5. Applies Singapore/British <-> US and unambiguous Singlish orthographic canonicalization
         plus English contraction expansion.
    """

    def __init__(self, mode: Literal["verbatim", "clean"] = "verbatim"):
        self.mode = mode
        self._whisper = _WhisperEnglishNormalizer() if _WhisperEnglishNormalizer else None

    def _replace_bracket(self, match: re.Match) -> str:
        inner = match.group(1).strip()
        if inner.lower() in NON_SPEECH_BRACKET_TAGS:
            return " "
        return f" {inner} "

    def _replace_paren(self, match: re.Match) -> str:
        inner = match.group(1).strip()
        low = inner.lower()
        if low in NON_SPEECH_BRACKET_TAGS:
            return " "
        if self.mode == "clean" and low in HESITATION_FILLERS:
            return " "
        return f" {inner} "

    def __call__(self, text: str) -> str:
        s = unicodedata.normalize("NFKC", text)
        # Normalize curly apostrophes/quotes
        s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')

        # 1. Remove speaker turn metadata and angle-bracket non-speech tags
        s = _SPEAKER_TAG_RE.sub(" ", s)
        s = _ANGLE_TAG_RE.sub(" ", s)

        # 2. Unwrap spoken IMDA discourse particles [lah] -> lah (drop non-speech tags like [laughter])
        s = _BRACKET_TAG_RE.sub(self._replace_bracket, s)

        # 3. Handle hesitation fillers (uh)/(um) according to mode
        s = _PAREN_TAG_RE.sub(self._replace_paren, s)

        # 4. Unwrap #local term# and !interjection! tags and hyphenated NSC names (Jay-#Chou# -> Jay Chou)
        s = _HASH_TERM_RE.sub(r" \1 ", s)
        s = _BANG_TERM_RE.sub(r" \1 ", s)

        # 5. Clean truncated-word marker ~ and hyphens between words
        s = s.replace("~", "")
        s = re.sub(r"(?<=\w)-(?=\w)", " ", s)

        # 6. Lowercase while preserving CJK & Tamil Unicode scripts
        s = s.lower()

        # 7. Remove punctuation while KEEPING Unicode letters (Latin, CJK, Tamil), digits, apostrophes, spaces
        out_chars: list[str] = []
        for ch in s:
            cat = unicodedata.category(ch)
            if ch == "'" or ch.isspace() or cat.startswith(("L", "N", "M")):
                out_chars.append(ch)
            else:
                out_chars.append(" ")
        s = "".join(out_chars)

        # 8. Token-level normalization (contractions, British/SG spelling, optional clean filler removal)
        tokens = s.split()
        norm_tokens: list[str] = []
        for tok in tokens:
            # Strip stray leading/trailing apostrophes
            tok = tok.strip("'")
            if not tok:
                continue
            if tok in CONTRACTIONS:
                norm_tokens.extend(CONTRACTIONS[tok].split())
                continue
            # Remove remaining internal apostrophes for Latin words (e.g., delmas' -> delmas)
            tok_no_apos = tok.replace("'", "")
            if self.mode == "clean" and tok_no_apos in HESITATION_FILLERS:
                continue
            if tok_no_apos in SG_SPELLING_MAP:
                norm_tokens.extend(SG_SPELLING_MAP[tok_no_apos].split())
            else:
                norm_tokens.append(tok_no_apos)

        return " ".join(norm_tokens)


def mixed_tokenize(text: str) -> list[str]:
    """Mixed-script tokenization for MER (SEAME / SwitchLingua standard).

    - Each CJK/Han ideograph is emitted as an individual token (character-level).
    - Contiguous Latin/Tamil/digit sequences are emitted as word tokens.
    """
    tokens: list[str] = []
    buf: list[str] = []
    for ch in text:
        if _CJK_RE.match(ch):
            if buf:
                tokens.append("".join(buf))
                buf = []
            tokens.append(ch)
        elif ch.isspace():
            if buf:
                tokens.append("".join(buf))
                buf = []
        else:
            buf.append(ch)
    if buf:
        tokens.append("".join(buf))
    return tokens
