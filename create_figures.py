#!/usr/bin/env python3
"""
Create comparison figures for the paper
"""

from PIL import Image
import os
import numpy as np

def create_comparison_figure():
    """Create side-by-side comparison of preprocessing methods."""
    
    # Create directories if needed
    os.makedirs("paper_figures", exist_ok=True)
    
    # Get sample tile
    sample_tile = "tile_x2048_y0.png"
    
    methods = [
        ('method1_basic', 'Method 1: Basic Percentile'),
        ('method2_adaptive', 'Method 2: Adaptive + Gamma (Selected)'),
        ('method3_contrast', 'Method 3: Contrast Enhanced'),
        ('method4_saturation', 'Method 4: Saturation Boost')
    ]
    
    # Load images
    images = []
    for method_dir, label in methods:
        img_path = f"preprocessing_comparison/{method_dir}/{sample_tile}"
        if os.path.exists(img_path):
            img = Image.open(img_path)
            images.append((img, label))
        else:
            print(f"Warning: {img_path} not found")
    
    if not images:
        print("No images found to create comparison")
        return
    
    # Create a 2x2 grid
    if len(images) >= 4:
        # Resize images to consistent size
        width, height = 256, 256
        resized_images = [img.resize((width, height), Image.Resampling.LANCZOS) for img, _ in images]
        
        # Create 2x2 grid
        grid_width = width * 2
        grid_height = height * 2
        
        grid = Image.new('RGB', (grid_width, grid_height))
        
        # Place images
        grid.paste(resized_images[0], (0, 0))          # Top-left
        grid.paste(resized_images[1], (width, 0))       # Top-right
        grid.paste(resized_images[2], (0, height))      # Bottom-left
        grid.paste(resized_images[3], (width, height))  # Bottom-right
        
        # Save
        output_path = "paper_figures/preprocessing_comparison.png"
        grid.save(output_path)
        print(f"Created: {output_path}")
    
    # Create a summary document
    with open("paper_figures/figure_instructions.md", "w") as f:
        f.write("# Figure Placement Instructions\n\n")
        f.write("## Figure 1: Preprocessing Method Comparison\n")
        f.write("Use: `paper_figures/preprocessing_comparison.png`\n")
        f.write("Shows 2×2 grid comparing four preprocessing methods\n\n")
        f.write("## Figure 2: Dataset Tile Examples\n")
        f.write("Use actual tiles from: `sentinel2_tiles/true_rgb/`\n\n")
        f.write("## Figure 3: RGB Composite Variants\n")
        f.write("Use same tile from all three RGB directories\n\n")

if __name__ == "__main__":
    create_comparison_figure()

