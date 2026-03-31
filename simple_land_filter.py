#!/usr/bin/env python3
"""
Simple land-based tile filtering
Filter out ocean tiles and keep only land suitable for segmentation
"""

import os
import numpy as np
from PIL import Image
from tqdm import tqdm
import shutil

def is_land_tile(image_path):
    """Check if tile has sufficient land features for segmentation."""
    try:
        img = Image.open(image_path)
        img_array = np.array(img)
        
        red = img_array[:, :, 0].astype(np.float32)
        green = img_array[:, :, 1].astype(np.float32)
        blue = img_array[:, :, 2].astype(np.float32)
        
        # 1. Check for too much ocean blue (>40% of tile)
        is_ocean_blue = (blue > red + 20) & (blue > green + 20) & (blue > 80)
        ocean_ratio = np.sum(is_ocean_blue) / (256 * 256)
        
        if ocean_ratio > 0.4:  # More than 40% ocean
            return False
        
        # 2. Check for sufficient variation (not uniform water/uninteresting)
        color_variance = np.var(img_array.reshape(-1, 3), axis=0).sum()
        if color_variance < 500:  # Too uniform
            return False
        
        # 3. Check for sufficient features (edge-like structures)
        # Use simple gradient approximation
        gray = 0.299 * red + 0.587 * green + 0.114 * blue
        edge_strength = np.std(np.diff(gray)) * 10  # Approximate edge detection
        
        if edge_strength < 1:  # No edges = featureless
            return False
        
        # 4. Check for vegetation or urban (actual land features)
        is_green = (green > red + 15) & (green > blue + 15)
        green_ratio = np.sum(is_green) / (256 * 256)
        
        is_bright = (red + green + blue > 120)  # Urban/built up
        bright_ratio = np.sum(is_bright) / (256 * 256)
        
        # Need at least 10% vegetation OR 15% urban features
        if green_ratio > 0.10 or bright_ratio > 0.15:
            return True
        
        # Additional check: non-uniform, non-ocean
        if color_variance > 1000 and ocean_ratio < 0.3:
            return True
        
        return False
        
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    print("Filtering land-only tiles for segmentation...")
    
    source_base = "sentinel2_tiles"
    target_base = "sentinel2_tiles_final"
    
    tile_types = ['true_rgb', 'false_color', 'natural_color']
    
    for tile_type in tile_types:
        source_dir = os.path.join(source_base, tile_type)
        target_dir = os.path.join(target_base, tile_type)
        
        if not os.path.exists(source_dir):
            continue
            
        os.makedirs(target_dir, exist_ok=True)
        
        all_tiles = sorted([f for f in os.listdir(source_dir) if f.endswith('.png')])
        
        kept = []
        removed = []
        
        print(f"\nFiltering {tile_type}...")
        
        for tile in tqdm(all_tiles, desc=tile_type):
            tile_path = os.path.join(source_dir, tile)
            
            if is_land_tile(tile_path):
                kept.append(tile)
                shutil.copy2(tile_path, os.path.join(target_dir, tile))
            else:
                removed.append(tile)
        
        print(f"  Kept: {len(kept)} ({len(kept)/len(all_tiles)*100:.1f}%)")
        print(f"  Removed: {len(removed)} ({len(removed)/len(all_tiles)*100:.1f}%)")
    
    print(f"\nFiltered dataset created in: {target_base}")

if __name__ == "__main__":
    main()

