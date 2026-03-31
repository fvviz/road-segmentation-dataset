#!/usr/bin/env python3
"""
Advanced preprocessing pipeline for Sentinel-2 tiles
Generates multiple preprocessing versions for comparison
"""

import os
import zipfile
import numpy as np
from PIL import Image
import tempfile
import rasterio
from rasterio.windows import Window
from tqdm import tqdm
import glob

def extract_sentinel2_bands(zip_path, temp_dir=None):
    """Extract Sentinel-2 bands from zip file."""
    if temp_dir is None:
        temp_dir = tempfile.mkdtemp()
    
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        zip_file.extractall(temp_dir)
    
    safe_dirs = glob.glob(os.path.join(temp_dir, "*.SAFE"))
    if not safe_dirs:
        raise ValueError("No SAFE directory found")
    
    safe_dir = safe_dirs[0]
    img_data_dirs = glob.glob(os.path.join(safe_dir, "GRANULE", "*", "IMG_DATA"))
    if not img_data_dirs:
        raise ValueError("No IMG_DATA directory found")
    
    img_data_dir = img_data_dirs[0]
    
    band_files = {}
    for band in ['B02', 'B03', 'B04', 'B08']:
        patterns = [
            os.path.join(img_data_dir, "R10m", f"*{band}_10m.jp2"),
            os.path.join(img_data_dir, f"*{band}_10m.jp2"),
            os.path.join(img_data_dir, f"*{band}*.jp2")
        ]
        
        for pattern in patterns:
            files = glob.glob(pattern)
            if files:
                band_files[band] = files[0]
                break
    
    return band_files, temp_dir

def normalize_method_1_percentile(array):
    """Percentile-based normalization (1st-99th)."""
    array_float = array.astype(np.float32)
    p1 = np.percentile(array_float, 1)
    p99 = np.percentile(array_float, 99)
    
    if p99 <= p1:
        return np.zeros_like(array, dtype=np.uint8)
    
    array_clipped = np.clip(array_float, p1, p99)
    array_scaled = (array_clipped - p1) / (p99 - p1) * 255
    return array_scaled.astype(np.uint8)

def normalize_method_2_adaptive_stretch(array):
    """Adaptive histogram stretching with outlier rejection."""
    array_float = array.astype(np.float32)
    
    # Use 2nd-98th percentile for even more aggressive outlier rejection
    p2 = np.percentile(array_float, 2)
    p98 = np.percentile(array_float, 98)
    
    if p98 <= p2:
        return np.zeros_like(array, dtype=np.uint8)
    
    # Linear stretch
    array_clipped = np.clip(array_float, p2, p98)
    array_scaled = (array_clipped - p2) / (p98 - p2) * 255
    
    # Apply gamma correction for better visibility
    gamma = 1.2
    array_scaled = np.power(array_scaled / 255.0, 1/gamma) * 255
    
    return array_scaled.astype(np.uint8)

def normalize_method_3_contrast_enhanced(array):
    """Contrast-enhanced with local adaptive thresholding."""
    array_float = array.astype(np.float32)
    
    # Global percentile stretch
    p1 = np.percentile(array_float, 1)
    p99 = np.percentile(array_float, 99)
    
    if p99 <= p1:
        return np.zeros_like(array, dtype=np.uint8)
    
    # Normalize to 0-255
    array_clipped = np.clip(array_float, p1, p99)
    array_scaled = (array_clipped - p1) / (p99 - p1) * 255
    
    # Apply adaptive contrast
    mean = np.mean(array_scaled)
    std = np.std(array_scaled)
    
    # Enhance contrast by stretching around mean
    array_enhanced = (array_scaled - mean) * 1.5 + mean
    array_enhanced = np.clip(array_enhanced, 0, 255)
    
    return array_enhanced.astype(np.uint8)

def normalize_method_4_saturation_boost(array):
    """Percentile normalization with saturation boost for natural colors."""
    array_float = array.astype(np.float32)
    
    p1 = np.percentile(array_float, 1)
    p99 = np.percentile(array_float, 99)
    
    if p99 <= p1:
        return np.zeros_like(array, dtype=np.uint8)
    
    # Normalize
    array_clipped = np.clip(array_float, p1, p99)
    array_scaled = (array_clipped - p1) / (p99 - p1) * 255
    
    # Apply saturation boost (enhances color richness)
    mean = np.mean(array_scaled)
    diff = array_scaled - mean
    enhanced = mean + diff * 1.2  # Boost saturation by 20%
    enhanced = np.clip(enhanced, 0, 255)
    
    return enhanced.astype(np.uint8)

def create_rgb_tiles_with_multiple_preprocessing(band_files, x, y, tile_size):
    """Create RGB tile with 4 different preprocessing methods."""
    window = Window(x, y, tile_size, tile_size)
    
    try:
        datasets = {}
        for band, file_path in band_files.items():
            datasets[band] = rasterio.open(file_path)
        
        # Read bands
        blue = datasets['B02'].read(1, window=window) if 'B02' in datasets else None
        green = datasets['B03'].read(1, window=window) if 'B03' in datasets else None
        red = datasets['B04'].read(1, window=window) if 'B04' in datasets else None
        nir = datasets['B08'].read(1, window=window) if 'B08' in datasets else None
        
        for ds in datasets.values():
            ds.close()
        
        rgb_combinations = {}
        
        if blue is not None and green is not None and red is not None:
            # True RGB with 4 preprocessing methods
            r_norm1 = normalize_method_1_percentile(red)
            g_norm1 = normalize_method_1_percentile(green)
            b_norm1 = normalize_method_1_percentile(blue)
            rgb_combinations['method1_basic'] = np.dstack([r_norm1, g_norm1, b_norm1])
            
            r_norm2 = normalize_method_2_adaptive_stretch(red)
            g_norm2 = normalize_method_2_adaptive_stretch(green)
            b_norm2 = normalize_method_2_adaptive_stretch(blue)
            rgb_combinations['method2_adaptive'] = np.dstack([r_norm2, g_norm2, b_norm2])
            
            r_norm3 = normalize_method_3_contrast_enhanced(red)
            g_norm3 = normalize_method_3_contrast_enhanced(green)
            b_norm3 = normalize_method_3_contrast_enhanced(blue)
            rgb_combinations['method3_contrast'] = np.dstack([r_norm3, g_norm3, b_norm3])
            
            r_norm4 = normalize_method_4_saturation_boost(red)
            g_norm4 = normalize_method_4_saturation_boost(green)
            b_norm4 = normalize_method_4_saturation_boost(blue)
            rgb_combinations['method4_saturation'] = np.dstack([r_norm4, g_norm4, b_norm4])
        
        return rgb_combinations
        
    except Exception as e:
        print(f"Error at ({x}, {y}): {e}")
        return {}

def process_with_multiple_methods(zip_path, output_dir, tile_size=256, max_tiles=20):
    """Process tiles with multiple preprocessing methods for comparison."""
    
    print("Extracting Sentinel-2 bands...")
    band_files, temp_dir = extract_sentinel2_bands(zip_path)
    
    print(f"Found bands: {list(band_files.keys())}")
    
    first_band = list(band_files.values())[0]
    with rasterio.open(first_band) as ds:
        width, height = ds.width, ds.height
        print(f"Image dimensions: {width} x {height}")
    
    # Create output directories for each method
    methods = ['method1_basic', 'method2_adaptive', 'method3_contrast', 'method4_saturation']
    for method in methods:
        os.makedirs(os.path.join(output_dir, method), exist_ok=True)
    
    tiles_x = width // tile_size
    tiles_y = height // tile_size
    
    print(f"Processing {max_tiles} tiles with 4 preprocessing methods...")
    
    tiles_created = 0
    step_x = max(1, tiles_x // int(np.sqrt(max_tiles)))
    step_y = max(1, tiles_y // int(np.sqrt(max_tiles)))
    
    for y in tqdm(range(0, tiles_y, step_y), desc="Processing"):
        for x in range(0, tiles_x, step_x):
            if tiles_created >= max_tiles:
                break
            
            actual_x = x * tile_size
            actual_y = y * tile_size
            
            rgb_combinations = create_rgb_tiles_with_multiple_preprocessing(
                band_files, actual_x, actual_y, tile_size)
            
            if rgb_combinations:
                for method_name, rgb_array in rgb_combinations.items():
                    filename = f"tile_x{actual_x}_y{actual_y}.png"
                    filepath = os.path.join(output_dir, method_name, filename)
                    Image.fromarray(rgb_array).save(filepath)
                
                tiles_created += 1
        
        if tiles_created >= max_tiles:
            break
    
    # Clean up
    import shutil
    shutil.rmtree(temp_dir)
    
    print(f"Created {tiles_created} tiles with 4 preprocessing methods!")
    print(f"Check: {output_dir}")

def main():
    zip_file = "SEN2C_MSI_zzz_06OCT2025_119_T44PMV_ESA_STUBBAOJD_20251006T093213.zip"
    output_dir = "preprocessing_comparison"
    
    if not os.path.exists(zip_file):
        print(f"Error: {zip_file} not found!")
        return
    
    print("Creating preprocessing comparison tiles...")
    print("4 different methods will be applied for visual comparison")
    
    process_with_multiple_methods(zip_file, output_dir, tile_size=256, max_tiles=15)

if __name__ == "__main__":
    main()

