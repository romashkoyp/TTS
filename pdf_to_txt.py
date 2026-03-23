import fitz  # PyMuPDF - best for accuracy

def extract_pdf_pages(pdf_path):
    """Extract text page-by-page to maintain structure"""
    doc = fitz.open(pdf_path)
    pages = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        if text.strip():  # Skip empty pages
            pages.append((page_num + 1, text))
    doc.close()
    return pages

pages = extract_pdf_pages("VNTEAS_2026_1.pdf")
print(f"Extracted {len(pages)} pages")
print(pages[:30])  # Print first 10 pages

# save to text file
with open("source.txt", "w", encoding="utf-8") as f:
    for page_num, text in pages:
        f.write(f"\n\n--- Page {page_num} ---\n\n")
        f.write(text)