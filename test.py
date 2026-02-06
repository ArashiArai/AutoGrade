import easyocr
reader = easyocr.Reader(['en'], gpu=False)
print("✅ EasyOCR loaded!")

import nltk
from nltk.corpus import words
print("✅ NLTK words loaded:", len(words.words()) > 0)

from fuzzywuzzy import fuzz
print("✅ FuzzyWuzzy works:", fuzz.ratio("hello", "hallo") == 80)