#!/usr/bin/env python3
"""
Filter out ocean tiles from the dataset
Detect tiles that are primarily blue ocean and remove them
"""

import os
import numpy as np
from PIL import Image
from tqdm import tqdm
import shutil

def is_ocean_tile(image_path, blue_threshold=0.3):
    """
    Check if a tile is primarily ocean.
    
    Args:
        image_path: Path to image file
        blue_threshold: Percentage of pixels that need to be blue to classify as ocean
    
    Returns:
        True if tile is primarily ocean, False otherwise
    """
    try:
        # Load image
        img = Image.open(image_path)
        img_array = np.array(img)
        
        # Convert to float for calculation
        img_float = img_array.astype(np.float32)
        
        # Extract RGB channels
        red = img_float[:, :, 0]
        green = img_float[:, :, 1]
        blue = img_float[:, :, 2]
        
        # Ocean is characterized by:
        # 1. Blue channel dominant
        # 2. Low red and green values
        # 3. Most pixels fall in blue range
        
        # Define ocean blue color range (adjusted for 8-bit)
        # Ocean typically: B > R and B > G, and relatively high blue values
        is_blue = (blue > red) & (blue > green) & (blue > 80)
        
        # Also check for very uniform blue (consistent ocean color)
        blue_pixel_ratio = np.sum(is_blue) / (img_array.shape[0] * img_array.shape[1])
        
        # Additional check: uniform color variance (water is relatively uniform)
        color_variance = np.var(img_float.reshape(-1, 3), axis=0).sum()
        
        # Classification logic:
        # 1. More than threshold% of pixels are blue
        # 2. Low color variance (uniform ocean)
        # 3. Mean blue > mean red and mean blue > mean green
        
        mean_blue = np.mean(blue)
        mean_red = np.mean(red)
        mean_green = np.mean(green)
        
        is_ocean = (
            blue_pixel_ratio > blue_threshold and  # Majority blue pixels
            mean_blue > mean_red and                # Blue dominant
            mean_blue > mean_green and              # Blue dominant
            color_variance < 5000                    # Relatively uniform (water)
        )
        
        return is_ocean
        
    except Exception as e:
        print(f"Error processing {image_path}: {e}")
        return False

def filter_ocean_tiles(source_dir, target_dir, tile_type):
    """
    Filter out ocean tiles from a directory.
    
    Args:
        source_dir: Source directory with all tiles
        target_dir: Directory to save filtered tiles
        tile_type: Type of tiles ('true_rgb', 'false_color', 'natural_color')
    """
    # Create target directory
    os.makedirs(target_dir, exist_ok=True)
    
    # Get all tiles
    all_tiles = sorted([f for f in os.listdir(source_dir) if f.endswith('.png')])
    
    ocean_tiles = []
    non_ocean_tiles = []
    
    print(f"\nAnalyzing {len(all_tiles)} {tile_type} tiles...")
    
    for tile in tqdm(all_tiles, desc=f"Checking {tile_type}"):
        tile_path = os.path.join(source_dir, tile)
        
        if is_ocean_tile(tile_path):
            ocean_tiles.append(tile)
        else:
            non_ocean_tiles.append(tile)
            # Copy to target directory
            shutil.copy2(tile_path, os.path.join(target_dir, tile))
    
    print(f"\n{tile_type} Results:")
    print(f"  Ocean tiles: {len(ocean_tiles)} ({len(ocean_tiles)/len(all_tiles)*100:.1f}%)")
    print(f"  Land tiles: {len(non_ocean_tiles)} ({len(non_ocean_tiles)/len(all_tiles)*100:.1f}%)")
    
    return ocean_tiles, non_ocean_tiles

def main():
    print("Filtering ocean tiles from dataset...")
    print("This will remove tiles that are primarily blue ocean.")
    
    # Define directories
    source_base = "sentinel2_tiles"
    target_base = "sentinel2_tiles_filtered"
    
    # Process each type
    tile_types = ['true_rgb', 'false_color', 'natural_color']
    
    all_ocean_tiles = set()
    all_land_tiles = set()
    
    for tile_type in tile_types:
        source_dir = os.path.join(source_base, tile_type)
        target_dir = os.path.join(target_base, tile_type)
        
        if os.path.exists(source_dir):
            ocean_tiles, non_ocean_tiles = filter_ocean_tiles(source_dir, target_dir, tile_type)
            all_ocean_tiles.update(ocean_tiles)
            all_land_tiles.update(non_ocean_tiles)
    
    # Find tiles that should be kept (present in any type)
    # If a tile is ocean in all 3 types, remove it completely
    tiles_to_keep = set()
    
    print("\nCross-referencing across RGB types...")
    print("Checking for consensus on ocean vs land...")
    
    # Check each unique tile name
    unique_tiles = set()
    for tile_type in tile_types:
        source_dir = os.path.join(source_base, tile_type)
        if os.path.exists(source_dir):
            tiles = [f for f in os.listdir(source_dir) if f.endswith('.png')]
            unique_tiles.update(tiles)
    
    # For each tile, check if it's ocean in all 3 types
    truly_ocean = []
    truly_land = []
    
    for tile in unique_tiles:
        ocean_count = 0
        for tile_type in tile_types:
            source_dir = os.path.join(source_base, tile_type)
            tile_path = os.path.join(source_dir, tile)
            if os.path.exists(tile_path):
                if is_ocean_tile(tile_path):
                    ocean_count += 1
        
        # If ocean in all types, it's truly ocean
        if ocean_count == 3:
            truly_ocean.append(tile)
        else:
            truly_land.append(tile)
    
    print(f"\nFinal Summary:")
    print(f"  Ocean tiles (all 3 types): {len(truly_ocean)}")
    print(f"  Land tiles (to keep): {len(truly_land)}")
    print(f"  Total unique tiles: {len(unique_tiles)}")
    
    print(f"\nFiltered dataset created in: {target_base}")
    print(f"Kept {len(truly_land)} unique locations with land features.")

if __name__ == "__main__":
    main()

