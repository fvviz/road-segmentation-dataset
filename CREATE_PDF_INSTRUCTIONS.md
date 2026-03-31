# How to Create PDF from Finalized Paper

## Option 1: Print from Browser (Easiest)

1. Open the markdown file `FINALIZED_PAPER.md` in any markdown viewer or editor that can render markdown
2. Use "Print" function (Cmd+P on Mac, Ctrl+P on Windows)
3. Select "Save as PDF" as the destination
4. Make sure "Background graphics" or "Print backgrounds" is enabled
5. Set margins to 2cm and ensure white background
6. Save as `FINALIZED_PAPER.pdf`

## Option 2: Online Markdown to PDF Converter

1. Go to https://www.markdowntopdf.com/ or similar service
2. Upload `FINALIZED_PAPER.md`
3. Download the generated PDF
4. Make sure it has white background

## Option 3: Using Pandoc (Command Line)

If you have pandoc installed:
```bash
pandoc FINALIZED_PAPER.md -o FINALIZED_PAPER.pdf --pdf-engine=xelatex -V geometry:margin=2cm
```

## Option 4: Using Visual Studio Code

1. Install "Markdown PDF" extension in VS Code
2. Open `FINALIZED_PAPER.md` in VS Code
3. Right-click and select "Markdown PDF: Export (pdf)"
4. Choose white background option

## Notes

- All figures are located in `paper_figures/` directory
- The paper references these figures: preprocessing_comparison.png, terrain_examples.png, rgb_variants.png
- Make sure figures are included when converting to PDF
- Final PDF should have white background as required

## Current Status

✅ FINALIZED_PAPER.md - Complete paper text
✅ paper_figures/preprocessing_comparison.png - Figure 1
✅ paper_figures/terrain_examples.png - Figure 2
✅ paper_figures/rgb_variants.png - Figure 3
✅ Dataset: 1,500 images in sentinel2_tiles/

All content is ready for PDF conversion!

