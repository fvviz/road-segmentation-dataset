#!/usr/bin/env python3
"""Create preprocessing comparison figure for paper"""

from PIL import Image
import os

def create_comparison():
    """Create 2x2 comparison grid of preprocessing methods."""
    
    os.makedirs("paper_figures", exist_ok=True)
    
    # Use actual tile that exists
    sample_tile = "tile_x0_y0.png"
    
    methods = ['method1_basic', 'method2_adaptive', 'method3_contrast', 'method4_saturation']
    
    images = []
    for method in methods:
        img_path = f"preprocessing_comparison/{method}/{sample_tile}"
        if os.path.exists(img_path):
            img = Image.open(img_path)
            images.append(img)
        else:
            print(f"Warning: {img_path} not found")
    
    if len(images) >= 4:
        # Create 2x2 grid
        width, height = 256, 256
        resized = [img.resize((width, height), Image.Resampling.LANCZOS) for img in images]
        
        grid = Image.new('RGB', (width * 2, height * 2))
        grid.paste(resized[0], (0, 0))
        grid.paste(resized[1], (width, 0))
        grid.paste(resized[2], (0, height))
        grid.paste(resized[3], (width, height))
        
        output_path = "paper_figures/preprocessing_comparison.png"
        grid.save(output_path)
        print(f"✓ Created: {output_path}")
    else:
        print(f"✗ Not enough images (found {len(images)}/4)")

if __name__ == "__main__":
    create_comparison()

