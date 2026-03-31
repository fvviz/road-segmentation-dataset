#!/usr/bin/env python3
"""
Advanced land-based tile filtering
Only keep tiles that are suitable for urban/road segmentation
Filter out: ocean, uniform areas, featureless regions
"""

import os
import numpy as np
from PIL import Image
from tqdm import tqdm
import shutil

def analyze_tile_content(image_path):
    """
    Analyze tile content and determine if it's suitable for land/road segmentation.
    
    Returns:
        dict with analysis results
    """
    try:
        # Load image
        img = Image.open(image_path)
        img_array = np.array(img)
        
        # Convert to float
        img_float = img_array.astype(np.float32)
        
        # Extract RGB channels
        red = img_float[:, :, 0]
        green = img_float[:, :, 1]
        blue = img_float[:, :, 2]
        
        # Analysis metrics
        analysis = {}
        
        # 1. Check for ocean water (blue dominant, low variance)
        ocean_blue = (blue > red + 30) & (blue > green + 30) & (blue > 100)
        ocean_ratio = np.sum(ocean_blue) / (img_array.shape[0] * img_array.shape[1])
        analysis['ocean_ratio'] = ocean_ratio
        
        # 2. Check color variance (water and uniform areas have low variance)
        color_variance = np.var(img_float.reshape(-1, 3), axis=0).sum()
        analysis['variance'] = color_variance
        
        # 3. Check for featureless areas (uniform colors)
        std_red = np.std(red)
        std_green = np.std(green)
        std_blue = np.std(blue)
        total_std = std_red + std_green + std_blue
        analysis['std'] = total_std
        
        # 4. Check for vegetation (green dominant)
        is_green = (green > red + 20) & (green > blue + 20)
        green_ratio = np.sum(is_green) / (img_array.shape[0] * img_array.shape[1])
        analysis['vegetation_ratio'] = green_ratio
        
        # 5. Check for urban/built-up (gray-brown tones)
        # Urban areas typically have balanced RGB or slight red/brown tint
        is_urban = (
            (red + green + blue > 150) &  # Not too dark
            (std_red + std_green + std_blue < 100)  # Relatively uniform (buildings)
        )
        urban_ratio = np.sum(is_urban) / (img_array.shape[0] * img_array.shape[1])
        analysis['urban_ratio'] = urban_ratio
        
        # 6. Edge detection (roads and structures have edges)
        from scipy import ndimage
        gray = 0.299 * red + 0.587 * green + 0.114 * blue
        edges = ndimage.sobel(gray)
        edge_strength = np.std(edges)
        analysis['edge_strength'] = edge_strength
        
        return analysis
        
    except Exception as e:
        print(f"Error analyzing {image_path}: {e}")
        return None

def should_keep_tile(analysis, strict_mode=True):
    """
    Determine if tile should be kept based on analysis.
    
    Args:
        analysis: Dictionary with analysis metrics
        strict_mode: If True, use strict criteria
    
    Returns:
        Boolean indicating if tile should be kept
    """
    if analysis is None:
        return False
    
    # Strict filtering criteria
    keep = True
    
    # Reject if mostly ocean
    if analysis['ocean_ratio'] > 0.4:  # More than 40% ocean
        keep = False
    
    # Reject if very low variance (uniform water/uninteresting areas)
    if analysis['variance'] < 1000:
        keep = False
    
    # Reject if very low standard deviation (featureless)
    if analysis['std'] < 20:
        keep = False
    
    # Reject if very low edge strength (no features)
    if analysis['edge_strength'] < 3:
        keep = False
    
    # Accept if has significant vegetation (land indicator)
    if analysis['vegetation_ratio'] > 0.3:
        keep = True
    
    # Accept if has urban features
    if analysis['urban_ratio'] > 0.3:
        keep = True
    
    # In strict mode, require both good variance and either vegetation or urban
    if strict_mode:
        if analysis['variance'] < 2000:
            return False
        if analysis['vegetation_ratio'] > 0.2 or analysis['urban_ratio'] > 0.2:
            return True
        return False
    
    return keep

def filter_directory(source_dir, target_dir, tile_type):
    """
    Filter tiles in a directory based on land analysis.
    """
    os.makedirs(target_dir, exist_ok=True)
    
    all_tiles = sorted([f for f in os.listdir(source_dir) if f.endswith('.png')])
    
    kept_tiles = []
    removed_tiles = []
    
    print(f"\nAnalyzing {len(all_tiles)} {tile_type} tiles...")
    
    for tile in tqdm(all_tiles, desc=f"Filtering {tile_type}"):
        tile_path = os.path.join(source_dir, tile)
        
        analysis = analyze_tile_content(tile_path)
        
        if should_keep_tile(analysis, strict_mode=True):
            kept_tiles.append(tile)
            shutil.copy2(tile_path, os.path.join(target_dir, tile))
        else:
            removed_tiles.append(tile)
    
    print(f"\n{tile_type} Results:")
    print(f"  Kept tiles: {len(kept_tiles)} ({len(kept_tiles)/len(all_tiles)*100:.1f}%)")
    print(f"  Removed tiles: {len(removed_tiles)} ({len(removed_tiles)/len(all_tiles)*100:.1f}%)")
    
    return kept_tiles, removed_tiles

def main():
    print("Advanced land-based tile filtering...")
    print("This will keep only tiles suitable for road/urban segmentation.")
    
    # Use original dataset (not the already filtered one)
    source_base = "sentinel2_tiles"
    target_base = "sentinel2_tiles_land_only"
    
    tile_types = ['true_rgb', 'false_color', 'natural_color']
    
    all_kept = set()
    all_removed = set()
    
    for tile_type in tile_types:
        source_dir = os.path.join(source_base, tile_type)
        target_dir = os.path.join(target_base, tile_type)
        
        if os.path.exists(source_dir):
            kept, removed = filter_directory(source_dir, target_dir, tile_type)
            all_kept.update(kept)
            all_removed.update(removed)
    
    # Find consensus across RGB types
    unique_tiles = set()
    for tile_type in tile_types:
        source_dir = os.path.join(source_base, tile_type)
        if os.path.exists(source_dir):
            tiles = [f for f in os.listdir(source_dir) if f.endswith('.png')]
            unique_tiles.update(tiles)
    
    truly_kept = []
    truly_removed = []
    
    for tile in unique_tiles:
        keep_count = 0
        remove_count = 0
        
        for tile_type in tile_types:
            source_dir = os.path.join(source_base, tile_type)
            tile_path = os.path.join(source_dir, tile)
            
            if os.path.exists(tile_path):
                analysis = analyze_tile_content(tile_path)
                if should_keep_tile(analysis, strict_mode=True):
                    keep_count += 1
                else:
                    remove_count += 1
        
        # Need consensus across types (keep if kept in majority)
        if keep_count >= 2:  # At least 2 out of 3 types should be kept
            truly_kept.append(tile)
        else:
            truly_removed.append(tile)
    
    print(f"\n=== FINAL SUMMARY ===")
    print(f"Land tiles kept: {len(truly_kept)}")
    print(f"Tiles removed: {len(truly_removed)}")
    print(f"Total tiles: {len(unique_tiles)}")
    print(f"Retention rate: {len(truly_kept)/len(unique_tiles)*100:.1f}%")
    print(f"\nLand-only dataset created in: {target_base}")

if __name__ == "__main__":
    main()

