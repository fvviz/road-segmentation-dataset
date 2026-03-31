#!/usr/bin/env python3
import PyPDF2

pdf_path = "maam ka paper.pdf"

with open(pdf_path, 'rb') as file:
    pdf_reader = PyPDF2.PdfReader(file)
    
    print(f"Total pages: {len(pdf_reader.pages)}\n")
    
    for i, page in enumerate(pdf_reader.pages[:3]):  # First 3 pages
        text = page.extract_text()
        print(f"=== Page {i+1} ===")
        print(text[:2000])  # First 2000 chars
        print("\n" + "="*80 + "\n")

