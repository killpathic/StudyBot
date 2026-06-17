"""Build the sample corpus shipped with the public repo.

Generates:
  data/pdfs/_sample/tronc_commun/anglais/lesson/sample_to_be.pdf
  data/pdfs/_sample/1bac/arabe/lesson/sample_hal.docx

These two files exist so `dvc repro ingest` works on a fresh clone with
no real corpus. They are original works (Walid G, 2026) and fall under
the repo's MIT OR Apache-2.0 dual license.

Run once from the repo root:
    python scripts/_dev/build_sample_corpus.py
"""

from pathlib import Path

from docx import Document
from fpdf import FPDF

REPO = Path(__file__).resolve().parents[2]
SAMPLE = REPO / "data" / "pdfs" / "_sample"


def build_to_be_pdf() -> Path:
    out = SAMPLE / "tronc_commun" / "anglais" / "lesson" / "sample_to_be.pdf"
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Tronc commun - English - Verb 'to be'", ln=True)
    pdf.ln(4)
    pdf.set_font("Helvetica", "", 11)
    body = [
        "Lesson: the verb 'to be' (etre) in the present simple.",
        "",
        "Affirmative forms:",
        "  I am  /  You are  /  He is  /  She is  /  It is",
        "  We are  /  You are  /  They are",
        "",
        "Negative forms: add 'not' after the verb.",
        "  I am not  /  He is not  /  They are not",
        "",
        "Interrogative forms: invert subject and verb.",
        "  Am I?  /  Is he?  /  Are they?",
        "",
        "Examples:",
        "  - She is a student.",
        "  - We are in Morocco.",
        "  - They are not tired.",
        "  - Are you ready?",
        "",
        "Common uses: identity, nationality, age, feelings, location.",
        "",
        "Note: this is a synthetic sample document shipped with StudyBot",
        "to make the demo work on a fresh clone. Replace with your own",
        "lesson material under data/pdfs/<level>/<branch>/<type>/.",
    ]
    for line in body:
        pdf.cell(0, 6, line, ln=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(out))
    return out


def build_hal_docx() -> Path:
    out = SAMPLE / "1bac" / "arabe" / "lesson" / "sample_hal.docx"
    doc = Document()
    doc.add_heading("1ère BAC - Arabe - درس الحال", level=1)
    doc.add_paragraph(
        "الحال اسم نكرة منصوب "
        "يبيّن هيئة صاحبه عند "
        "وقوع الفعل."
    )
    doc.add_paragraph(
        "أمثلة: "
        "جاء الطالبُ مبتسمًا. "
        "خرجتُ مسرورًا. "
        "عاد اللاعبونَ فرِحينَ."
    )
    doc.add_paragraph(
        "أنواع الحال: "
        "(1) حال مفردة، "
        "(2) حال جملة، "
        "(3) حال شبه جملة."
    )
    doc.add_paragraph(
        "Note (FR) : ceci est un document synthetique fourni avec StudyBot "
        "pour que la demo fonctionne sur un clone neuf. Remplacez-le par "
        "votre propre support de cours sous "
        "data/pdfs/<niveau>/<branche>/<type>/."
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return out


if __name__ == "__main__":
    p1 = build_to_be_pdf()
    p2 = build_hal_docx()
    print(f"wrote {p1.relative_to(REPO)} ({p1.stat().st_size} bytes)")
    print(f"wrote {p2.relative_to(REPO)} ({p2.stat().st_size} bytes)")
