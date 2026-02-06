import re
import nltk
import json
import os
from nltk.corpus import words
from fuzzywuzzy import fuzz
import easyocr

try:
    ENGLISH_WORDS = set(w.lower() for w in words.words())
except LookupError:
    nltk.download('words', quiet=True)
    ENGLISH_WORDS = set(w.lower() for w in words.words())

# OOAD Vocabulary (for fallback fuzzy matching)
OOAD_VOCAB = {
    "characteristics", "distributed", "systems", "are", "of", "the", "in", "to", "be", "use", "any", "or",
    "resource", "sharing", "hardware", "software", "data", "anywhere",
    "openness", "detailed", "interfaces", "components",
    "concurrency", "multiple", "operations", "tasks", "performed",
    "ability", "system", "need", "published", "parallel", "transparency",
    "encapsulation", "abstraction", "inheritance", "polymorphism",
    "four", "main", "interoperable", "extended", "through", "can", "scalability", "efficient", "when", "scaled", "task", "property", "label"
}

# 🔑 MODEL ANSWER (for auto-fix generation)
MODEL_ANSWER = "The four main characteristics of distributed systems are resource sharing openness concurrency and scalability."
MODEL_WORDS = set(MODEL_ANSWER.lower().split())

# 🔧 AUTO-GENERATE OCR FIXES FROM STUDENT + MODEL
def auto_build_ocr_fixes(student_words, model_words, threshold=65):  # ← LOWERED THRESHOLD
    fixes = {}
    for s_word in student_words:
        s_clean = re.sub(r'[^a-zA-Z]', '', s_word).lower()
        if len(s_clean) < 3 or s_clean in ENGLISH_WORDS:
            continue
        best_match, best_score = None, 0
        for m_word in model_words:
            score = fuzz.ratio(s_clean, m_word.lower())
            if score > best_score:
                best_score, best_match = score, m_word
        if best_score >= threshold and best_match and best_match != s_clean:
            fixes[s_word] = best_match
    return fixes

# ====== PERSISTENT OCR FIXES (load + save) ======
FIXES_FILE = "ocr_fixes.json"

# Load existing fixes (if any)
if os.path.exists(FIXES_FILE):
    with open(FIXES_FILE, "r") as f:
        OCR_FIXES = json.load(f)
else:
    # ✅ EXPANDED: Full manual fixes from your working version
    OCR_FIXES = {
        "Dui": "The", "Hie": "The", "Tne": "The", "Tre": "The", "He": "the", "he": "the",
        "Ruge": "four",
        "choraclevskcs": "characteristics",
        "cstbus": "systems",
        "fey": "of",
        "Ibuled": "published",
        "cC": "or",
        "chovrcleush": "concurrency",
        "slx": "is",
        "horcleoa": "hardware",
        "sAco": "software",
        "Vo": "to",
        "Resaur": "resource",
        "ce": "sharing",
        "Shan": "sharing",
        "nel": "and",
        "elaki": "data",
        "baeheen": "between",
        "usens": "use",
        "rnterapelal": "interoperable",
        "Gan": "can", "Can": "can",
        "Jrenolecl": "extended",
        "Jnrugh": "through",
        "lsheel": "published",
        "itefces": "interfaces",
        "Fents": "components",
        "an": "and", "@an": "and",
        "@Cces": "access", "Cces": "access",
        "Shored": "shared",
        "iaovr": "in",
        "(onWun": "concurrency", "onWun": "concurrency",
        "enc": "concurrency",
        "Knue": "need",
        "4o": "to", "peryurm": "perform",
        "anc": "and",
        "lem": "them",
        "Sca": "scalability",
        "cohan": "concurrent",
        "Scelec)": "scalability", "Scelec": "scalability",
        "Sff1": "efficient", "Sff": "efficient",
        "k(": "when",
        "m1ct": "scaled",
        "dssk": "task",
        "Laplan": "parallel",
        "Oncun": "concurrency",
        "cte": "and",
        "Daec": "data", "Daec@s": "data",
        "aal": "all",
        "SYstem": "system", "~System": "system",
        "Opennes": "openness",
        "Pob-": "property",
        "mony": "many",
        "tex": "next",
        "'lab_": "label", "lab": "label",
        "en": "and", "en/": "and",
        # Noise cleanup
        "8": "", "0": "", "6e": "be", "€": "", "$": "", "~J": "", "@": "", "5": "", "/": "", "'": "", "_": "", ".": "", "(": "", ")": "",
        "r": "", "c": "", "s": "", "k": "", "ct": "", "stem": "system",
        "4stem": "system",
        "24k": "up",
        "UP": "up",
        "'lab": "label",
        "4o_peryurm": "to perform"
    }

# ====== ALL FUNCTIONS BELOW ======

def clean_word_for_ocr(word):
    """Remove leading/trailing non-alphabetic characters"""
    word = re.sub(r'^[^a-zA-Z]+', '', word)
    word = re.sub(r'[^a-zA-Z]+$', '', word)
    return word

def is_real_english_word(word):
    """Check if cleaned word is in English dictionary"""
    clean = clean_word_for_ocr(word)
    return len(clean) > 0 and clean.lower() in ENGLISH_WORDS

def correct_to_ooad_term(word, vocab=OOAD_VOCAB, threshold=65):
    """Correct word to closest OOAD term if similarity >= threshold"""
    clean = clean_word_for_ocr(word)
    if len(clean) == 0:
        return word
    best_match = word
    best_score = 0
    for term in vocab:
        score = fuzz.ratio(clean.lower(), term.lower())
        if score > best_score:
            best_score = score
            best_match = term
    return best_match if best_score >= threshold else word

def safe_correct_word(word):
    """First apply OCR_FIXES, then protect real words, then fuzzy match"""
    if word in OCR_FIXES:
        fixed = OCR_FIXES[word]
        return fixed if fixed else ""
    if is_real_english_word(word):
        return word
    return correct_to_ooad_term(word)

# ================================
# 🖨️ RUN OCR
# ================================
reader = easyocr.Reader(['en'], gpu=False, verbose=False)
raw_results = reader.readtext("priyanka.JPG", detail=0)

print(" Raw OCR:")
for line in raw_results:
    print(line)

print("\n Corrected:")

corrected_lines = []
all_student_tokens = []  # Collect for auto-fixes

for line in raw_results:
    tokens = re.split(r'[_\s~@#$%^&*+=]+', line)
    cleaned_tokens = []
    for token in tokens:
        if len(token) == 0:
            continue
        if not any(c.isalpha() for c in token):
            continue
        if len(token) == 1 and token.lower() not in ['a', 'i']:
            continue
        all_student_tokens.append(token)  # ← collect for auto-fixes
        corrected = safe_correct_word(token)
        if corrected:
            cleaned_tokens.append(corrected)
    if cleaned_tokens:
        corrected_line = " ".join(cleaned_tokens)
        corrected_lines.append(corrected_line)
        print(corrected_line)

# ================================
# 🔁 AUTO-GENERATE NEW FIXES & SAVE
# ================================
new_fixes = auto_build_ocr_fixes(all_student_tokens, MODEL_WORDS)
OCR_FIXES.update(new_fixes)

# Save all fixes (manual + auto) for next run
with open(FIXES_FILE, "w") as f:
    json.dump(OCR_FIXES, f, indent=2)

print(f"\n✨ Auto-generated {len(new_fixes)} new fixes. Saved to {FIXES_FILE}")

# ================================
# 🧹 FINAL CLEANUP
# ================================
final_text = " ".join(corrected_lines)
final_text = re.sub(r'\s+', ' ', final_text).strip()
final_text = re.sub(r'\b(\w+)\s+\1\b', r'\1', final_text)
final_text = re.sub(r"[\'\"]", "", final_text)

print("\n FINAL CLEANED TEXT FOR GRADING:")
print("="*60)
print(final_text)
print("="*60)

# ================================
# 📊 AUTO-GRADE (Keyword Matching)
# ================================
student_words = set(final_text.lower().split())
expected_keywords = {"characteristics", "resource", "sharing", "openness", "concurrency", "scalability"}
matched = student_words & expected_keywords
score = len(matched) / len(expected_keywords)
print(f"\n📊 GRADE: {score:.2f}/1.0 ({len(matched)}/{len(expected_keywords)} keywords found)")