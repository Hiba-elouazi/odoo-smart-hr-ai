import pdfplumber
import pytesseract
from PIL import Image
import re
import spacy
import os

# Load spaCy model (optional)
try:
    nlp = spacy.load("en_core_web_sm")
except:
    nlp = None

SKILLS_FILE = os.path.join(os.path.dirname(__file__), "skills", "it_skills.txt")

def load_skill_list():
    """Load skills from text file."""
    if not os.path.exists(SKILLS_FILE):
        print(f"Skills file not found: {SKILLS_FILE}")
        return []
    with open(SKILLS_FILE, "r") as f:
        return [s.strip().lower() for s in f.readlines() if s.strip()]

def extract_text_from_pdf(path):
    """Extract text from PDF with pdfplumber, then OCR fallback."""
    text = ""

    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            extracted = page.extract_text()

            if extracted:
                text += extracted + "\n"
            else:
                # 🟢 OCR fallback
                img = page.to_image(resolution=300).original
                ocr_text = pytesseract.image_to_string(Image.fromarray(img))
                text += ocr_text + "\n"

    cleaned = text.strip()
    if not cleaned:
        raise ValueError("PDF unreadable or no text extracted (even with OCR)")
    return cleaned

def extract_skills(text, skill_list):
    """Return skills found in text using keyword matching."""
    found = set()
    text_lower = text.lower()

    for skill in skill_list:
        if skill in text_lower:
            found.add(skill)

    return sorted(list(found))

def extract_spacy_entities(text):
    """Optional named entity extraction."""
    if not nlp:
        return []
    doc = nlp(text)
    return list(set([ent.text.lower() for ent in doc.ents]))

def parse_cv(path):
    """Main function."""
    try:
        text = extract_text_from_pdf(path)
    except Exception as e:
        print("Unable to extract readable text from PDF.")
        print("Error:", e)
        return {
            "text": "",
            "skills": [],
            "entities": []
        }

    skill_list = load_skill_list()
    skills_found = extract_skills(text, skill_list)
    ents = extract_spacy_entities(text)

    return {
        "text": text,
        "skills": skills_found,
        "entities": ents,
    }

# CLI test
if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Usage: python cv_parser.py <file.pdf>")
        exit()

    path = sys.argv[1]
    result = parse_cv(path)

    print("Skills found:", result["skills"])
    print("Spacy ents (opt):", result["entities"])
