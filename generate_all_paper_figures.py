#!/usr/bin/env python3
"""Generate all figures for the research paper"""

from PIL import Image
import os

def create_2x2_grid(image_paths, output_path):
    """Create a 2x2 grid from 4 images."""
    if len(image_paths) < 4:
        print(f"Need 4 images, got {len(image_paths)}")
        return
    
    images = []
    for path in image_paths:
        if os.path.exists(path):
            img = Image.open(path)
            images.append(img)
        else:
            print(f"Warning: {path} not found")
    
    if len(images) < 4:
        return
    
    # Resize to consistent size
    width, height = 256, 256
    resized = [img.resize((width, height), Image.Resampling.LANCZOS) for img in images]
    
    # Create grid
    grid = Image.new('RGB', (width * 2, height * 2))
    grid.paste(resized[0], (0, 0))          # Top-left
    grid.paste(resized[1], (width, 0))       # Top-right
    grid.paste(resized[2], (0, height))     # Bottom-left
    grid.paste(resized[3], (width, height))  # Bottom-right
    
    grid.save(output_path)
    print(f"✓ Created: {output_path}")

def main():
    os.makedirs("paper_figures", exist_ok=True)
    
    print("Generating paper figures...")
    
    # Figure 1 is already done
    print("✓ Figure 1: Preprocessing comparison (already generated)")
    
    # Figure 2: Terrain examples
    terrain_tiles = [
        "sentinel2_tiles/true_rgb/tile_x2048_y2048.png",   # Urban
        "sentinel2_tiles/true_rgb/tile_x10240_y2048.png",  # Suburban
        "sentinel2_tiles/true_rgb/tile_x5120_y4096.png",   # Rural
        "sentinel2_tiles/true_rgb/tile_x8448_y768.png"     # Coastal
    ]
    
    # Try to find existing tiles or use first 4 available
    available_tiles = [f for f in terrain_tiles if os.path.exists(f)]
    if len(available_tiles) < 4:
        # Use any 4 tiles from the dataset
        all_tiles = [f"sentinel2_tiles/true_rgb/{f}" 
                     for f in os.listdir("sentinel2_tiles/true_rgb") 
                     if f.endswith('.png')][:4]
        available_tiles = all_tiles
    
    if len(available_tiles) >= 4:
        create_2x2_grid(available_tiles, "paper_figures/terrain_examples.png")
        print("✓ Figure 2: Terrain examples")
    
    # Figure 3: RGB variants
    sample_tile = "tile_x2048_y2048.png"
    rgb_variants = [
        f"sentinel2_tiles/true_rgb/{sample_tile}",
        f"sentinel2_tiles/false_color/{sample_tile}",
        f"sentinel2_tiles/natural_color/{sample_tile}"
    ]
    
    # Find any tile that exists in all 3 directories
    base_dir = "sentinel2_tiles/true_rgb/"
    if os.path.exists(base_dir):
        for tile_name in os.listdir(base_dir):
            if tile_name.endswith('.png'):
                variants = [
                    f"sentinel2_tiles/true_rgb/{tile_name}",
                    f"sentinel2_tiles/false_color/{tile_name}",
                    f"sentinel2_tiles/natural_color/{tile_name}"
                ]
                
                if all(os.path.exists(v) for v in variants):
                    images = [Image.open(v) for v in variants]
                    
                    # Create side-by-side comparison
                    width, height = 256, 256
                    comparison = Image.new('RGB', (width * 3, height))
                    for i, img in enumerate(images):
                        resized = img.resize((width, height), Image.Resampling.LANCZOS)
                        comparison.paste(resized, (i * width, 0))
                    
                    comparison.save("paper_figures/rgb_variants.png")
                    print("✓ Figure 3: RGB variants comparison")
                    break
    
    print("\nAll figures generated in: paper_figures/")

if __name__ == "__main__":
    main()

