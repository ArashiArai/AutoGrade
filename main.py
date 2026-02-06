import os
import json
from ocr_engine import run_ocr, tokenize_lines
from text_correction import (
    DEFAULT_OCR_FIXES,
    safe_correct_word,
    auto_build_ocr_fixes
)
from grader import grade_text
from config import MODEL_ANSWER,EXPECTED_KEYWORDS

# Paths
IMAGE_PATH = "s1.jpg"
FIXES_FILE = "ocr_fixes.json"

# Load or initialize OCR fixes
if os.path.exists(FIXES_FILE):
    with open(FIXES_FILE, "r") as f:
        ocr_fixes = json.load(f)
else:
    ocr_fixes = DEFAULT_OCR_FIXES.copy()

# Run OCR
print("📝 Running OCR...")
raw_results = run_ocr(IMAGE_PATH)
for line in raw_results:
    print(line)

# Tokenize
all_tokens, corrected_lines = tokenize_lines(raw_results)

# Correct tokens
corrected_final_lines = []
for line in corrected_lines:
    corrected_tokens = [
        safe_correct_word(token, ocr_fixes) 
        for token in line.split()
    ]
    corrected_final_lines.append(" ".join(filter(None, corrected_tokens)))

# Build final text
final_text = " ".join(corrected_final_lines)
final_text = " ".join(final_text.split())  # normalize spaces

# Auto-generate new fixes
model_words = set(MODEL_ANSWER.lower().split())
new_fixes = auto_build_ocr_fixes(all_tokens, model_words)
ocr_fixes.update(new_fixes)

# Save fixes
with open(FIXES_FILE, "w") as f:
    json.dump(ocr_fixes, f, indent=2)

print(f"\n✨ Auto-generated {len(new_fixes)} new fixes. Saved to {FIXES_FILE}")

# Final cleanup
final_text = " ".join(final_text.split())
print("\n🎯 FINAL CLEANED TEXT FOR GRADING:")
print("="*60)
print(final_text)
print("="*60)

# Grade
score, matched, missing = grade_text(final_text)
print(f"\n📊 GRADE: {score:.2f}/1.0 ({len(matched)}/{len(EXPECTED_KEYWORDS)} keywords found)")