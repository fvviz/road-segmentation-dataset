#!/usr/bin/env python3
"""
STRICT land-only filter
Removes ALL ocean tiles aggressively
"""

import os
import numpy as np
from PIL import Image
from tqdm import tqdm
import shutil

def is_land_tile_strict(image_path):
    """STRICT checking for land-only tiles."""
    try:
        img = Image.open(image_path)
        img_array = np.array(img)
        
        red = img_array[:, :, 0].astype(np.float32)
        green = img_array[:, :, 1].astype(np.float32)
        blue = img_array[:, :, 2].astype(np.float32)
        
        # STRICT Ocean Detection
        # Ocean has: high blue, blue > red, blue > green
        is_ocean_blue = (blue > red + 15) & (blue > green + 15) & (blue > 60)
        ocean_ratio = np.sum(is_ocean_blue) / (256 * 256)
        
        # AGGRESSIVE: Reject if > 20% ocean pixels
        if ocean_ratio > 0.20:
            return False
        
        # Check for uniform blue (ocean characteristic)
        blue_values = blue.flatten()
        blue_std = np.std(blue_values)
        if blue_std < 15 and ocean_ratio > 0.10:  # Uniform blue
            return False
        
        # Check color variance (water has low variance)
        color_variance = np.var(img_array.reshape(-1, 3), axis=0).sum()
        if color_variance < 2000 and ocean_ratio > 0.15:
            return False
        
        # ENSURE land features exist
        # Check for vegetation (green dominant)
        is_green = (green > red + 10) & (green > blue + 10) & (green > 60)
        green_ratio = np.sum(is_green) / (256 * 256)
        
        # Check for urban/built-up (bright areas)
        is_bright = (red + green + blue > 100)
        bright_ratio = np.sum(is_bright) / (256 * 256)
        
        # Check for brown/urban areas
        is_brown_urban = (red > 50) & (green > 40) & (blue > 30) & (red + green + blue < 250)
        brown_ratio = np.sum(is_brown_urban) / (256 * 256)
        
        # NEED significant land features
        if green_ratio > 0.15:  # Good vegetation
            return True
        
        if bright_ratio > 0.30:  # Urban/bright areas
            return True
        
        if brown_ratio > 0.20:  # Brown/urban tones
            return True
        
        # If variance is high enough and not too much ocean
        if color_variance > 3000 and ocean_ratio < 0.15:
            return True
        
        # Final check: not uniform blue water
        if blue_std > 20 and ocean_ratio < 0.15:
            return True
        
        return False
        
    except Exception as e:
        print(f"Error: {e}")
        return False

def main():
    print("STRICT land filtering - removing ALL ocean tiles...")
    
    source_base = "sentinel2_tiles"
    target_base = "sentinel2_tiles_strict"
    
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
        
        print(f"\nSTRICT filtering {tile_type}...")
        
        for tile in tqdm(all_tiles, desc=tile_type):
            tile_path = os.path.join(source_dir, tile)
            
            if is_land_tile_strict(tile_path):
                kept.append(tile)
                shutil.copy2(tile_path, os.path.join(target_dir, tile))
            else:
                removed.append(tile)
        
        print(f"  ✅ Kept: {len(kept)} ({len(kept)/len(all_tiles)*100:.1f}%)")
        print(f"  ❌ Removed: {len(removed)} ({len(removed)/len(all_tiles)*100:.1f}%)")
    
    print(f"\n✅ STRICT land-only dataset: {target_base}")
    
    # Count final tiles
    true_rgb_tiles = len([f for f in os.listdir(os.path.join(target_base, 'true_rgb')) if f.endswith('.png')])
    print(f"\n📊 Final count: {true_rgb_tiles} land-only tiles")

if __name__ == "__main__":
    main()

