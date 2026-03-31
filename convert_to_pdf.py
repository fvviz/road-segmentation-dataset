#!/usr/bin/env python3
"""
Convert markdown paper to PDF with proper formatting
"""

from markdown import markdown
from weasyprint import HTML, CSS
import os

def convert_md_to_pdf():
    """Convert FINALIZED_PAPER.md to PDF with white background."""
    
    # Read markdown file
    with open("FINALIZED_PAPER.md", "r") as f:
        md_content = f.read()
    
    # Convert to HTML
    html_content = markdown(md_content, extensions=['tables', 'fenced_code'])
    
    # Add white background CSS
    full_html = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        @page {{
            margin: 2cm;
            background: white;
        }}
        body {{
            font-family: "Times New Roman", serif;
            font-size: 12pt;
            line-height: 1.6;
            color: black;
            background: white;
            padding: 20px;
        }}
        h1 {{
            font-size: 18pt;
            font-weight: bold;
            margin-top: 20px;
            margin-bottom: 10px;
        }}
        h2 {{
            font-size: 16pt;
            font-weight: bold;
            margin-top: 15px;
            margin-bottom: 8px;
        }}
        h3 {{
            font-size: 14pt;
            font-weight: bold;
            margin-top: 12px;
            margin-bottom: 6px;
        }}
        p {{
            margin-bottom: 10px;
        }}
        table {{
            border-collapse: collapse;
            margin: 15px 0;
            width: 100%;
        }}
        th, td {{
            border: 1px solid black;
            padding: 6px;
            text-align: left;
        }}
        th {{
            background-color: #f0f0f0;
            font-weight: bold;
        }}
        img {{
            max-width: 100%;
            height: auto;
            display: block;
            margin: 20px auto;
        }}
        code {{
            background-color: #f5f5f5;
            padding: 2px 4px;
            border-radius: 3px;
        }}
        .caption {{
            font-style: italic;
            font-size: 10pt;
            text-align: center;
            margin-bottom: 20px;
        }}
    </style>
</head>
<body>
{html_content}
</body>
</html>
"""
    
    # Save HTML
    with open("paper_temporary.html", "w") as f:
        f.write(full_html)
    
    print("HTML created. Converting to PDF...")
    
    try:
        # Convert to PDF
        html_doc = HTML(string=full_html, base_url=os.getcwd())
        html_doc.write_pdf("FINALIZED_PAPER.pdf")
        print("✓ PDF created: FINALIZED_PAPER.pdf")
        
        # Clean up
        os.remove("paper_temporary.html")
        
    except Exception as e:
        print(f"Error: {e}")
        print("\nIf you don't have weasyprint, install it with:")
        print("pip install weasyprint")

if __name__ == "__main__":
    convert_md_to_pdf()

