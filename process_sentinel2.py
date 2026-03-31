#!/usr/bin/env python3
"""
Process Sentinel-2C data to create proper RGB satellite imagery tiles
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
    
    # Extract the zip file
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        zip_file.extractall(temp_dir)
    
    # Find the SAFE directory
    safe_dirs = glob.glob(os.path.join(temp_dir, "*.SAFE"))
    if not safe_dirs:
        raise ValueError("No SAFE directory found in zip file")
    
    safe_dir = safe_dirs[0]
    
    # Find the IMG_DATA directory
    img_data_dirs = glob.glob(os.path.join(safe_dir, "GRANULE", "*", "IMG_DATA"))
    if not img_data_dirs:
        raise ValueError("No IMG_DATA directory found")
    
    img_data_dir = img_data_dirs[0]
    
    # Find the 10m resolution bands
    band_files = {}
    
    # Look for 10m resolution bands (B02, B03, B04, B08)
    for band in ['B02', 'B03', 'B04', 'B08']:
        # Try different patterns
        patterns = [
            os.path.join(img_data_dir, "R10m", f"*{band}_10m.jp2"),
            os.path.join(img_data_dir, f"*{band}_10m.jp2"),
            os.path.join(img_data_dir, f"*{band}*.jp2")
        ]
        
        for pattern in patterns:
            files = glob.glob(pattern)
            if files:
                band_files[band] = files[0]
                print(f"Found {band}: {files[0]}")
                break
        else:
            print(f"Warning: {band} band not found")
    
    return band_files, temp_dir

def create_rgb_tile(band_files, x, y, tile_size, output_path):
    """Create RGB tile from Sentinel-2 bands."""
    try:
        # Open the bands
        datasets = {}
        for band, file_path in band_files.items():
            datasets[band] = rasterio.open(file_path)
        
        # Read the tile from each band
        window = Window(x, y, tile_size, tile_size)
        
        # Read bands (B02=Blue, B03=Green, B04=Red, B08=NIR)
        blue = datasets['B02'].read(1, window=window) if 'B02' in datasets else None
        green = datasets['B03'].read(1, window=window) if 'B03' in datasets else None
        red = datasets['B04'].read(1, window=window) if 'B04' in datasets else None
        nir = datasets['B08'].read(1, window=window) if 'B08' in datasets else None
        
        # Close datasets
        for ds in datasets.values():
            ds.close()
        
        # Create different RGB combinations
        rgb_combinations = {}
        
        # 1. True RGB (if we have all bands)
        if blue is not None and green is not None and red is not None:
            rgb_combinations['true_rgb'] = np.dstack([red, green, blue])
        
        # 2. False color (NIR-Red-Green)
        if nir is not None and red is not None and green is not None:
            rgb_combinations['false_color'] = np.dstack([nir, red, green])
        
        # 3. Natural color (Red-Green-Blue, using NIR as blue if no blue)
        if red is not None and green is not None:
            blue_band = blue if blue is not None else nir
            if blue_band is not None:
                rgb_combinations['natural_color'] = np.dstack([red, green, blue_band])
        
        return rgb_combinations
        
    except Exception as e:
        print(f"Error creating tile at ({x}, {y}): {e}")
        return {}

def normalize_rgb(rgb_array):
    """Normalize RGB array to 0-255 range."""
    # Convert to float
    rgb_float = rgb_array.astype(np.float32)
    
    # Get percentiles for normalization
    p1 = np.percentile(rgb_float, 1)
    p99 = np.percentile(rgb_float, 99)
    
    # Normalize
    rgb_norm = np.clip(rgb_float, p1, p99)
    if p99 > p1:
        rgb_norm = (rgb_norm - p1) / (p99 - p1) * 255
    else:
        rgb_norm = np.zeros_like(rgb_norm)
    
    return rgb_norm.astype(np.uint8)

def process_sentinel2_tiles(zip_path, output_dir, tile_size=256, max_tiles=30):
    """Process Sentinel-2 data into RGB tiles."""
    
    print("Extracting Sentinel-2 bands...")
    band_files, temp_dir = extract_sentinel2_bands(zip_path)
    
    print(f"Found bands: {list(band_files.keys())}")
    
    # Get image dimensions from first band
    first_band = list(band_files.values())[0]
    with rasterio.open(first_band) as ds:
        width, height = ds.width, ds.height
        print(f"Image dimensions: {width} x {height}")
    
    # Create output directories
    output_dirs = {}
    for combo in ['true_rgb', 'false_color', 'natural_color']:
        output_dirs[combo] = os.path.join(output_dir, combo)
        os.makedirs(output_dirs[combo], exist_ok=True)
    
    # Calculate grid
    tiles_x = width // tile_size
    tiles_y = height // tile_size
    
    print(f"Extracting {max_tiles} tiles from {tiles_x * tiles_y} possible tiles...")
    
    tiles_created = 0
    
    # Extract tiles in a grid pattern
    step_x = max(1, tiles_x // int(np.sqrt(max_tiles)))
    step_y = max(1, tiles_y // int(np.sqrt(max_tiles)))
    
    for y in tqdm(range(0, tiles_y, step_y), desc="Processing tiles"):
        for x in range(0, tiles_x, step_x):
            if tiles_created >= max_tiles:
                break
            
            actual_x = x * tile_size
            actual_y = y * tile_size
            
            # Create RGB combinations
            rgb_combinations = create_rgb_tile(band_files, actual_x, actual_y, tile_size, None)
            
            if rgb_combinations:
                # Save each RGB combination
                for combo_name, rgb_array in rgb_combinations.items():
                    if combo_name in output_dirs:
                        # Normalize the RGB array
                        rgb_normalized = normalize_rgb(rgb_array)
                        
                        # Save the tile
                        filename = f"tile_x{actual_x}_y{actual_y}.png"
                        filepath = os.path.join(output_dirs[combo_name], filename)
                        Image.fromarray(rgb_normalized).save(filepath)
                
                tiles_created += 1
            
        if tiles_created >= max_tiles:
            break
    
    # Clean up
    import shutil
    shutil.rmtree(temp_dir)
    
    print(f"Created {tiles_created} tiles!")
    for combo_name, dir_path in output_dirs.items():
        print(f"  {combo_name}: {dir_path}")

def main():
    zip_file = "SEN2C_MSI_zzz_06OCT2025_119_T44PMV_ESA_STUBBAOJD_20251006T093213.zip"
    output_dir = "sentinel2_tiles"
    
    if not os.path.exists(zip_file):
        print(f"Error: {zip_file} not found!")
        return
    
    print("Processing Sentinel-2C data...")
    print("This will create proper RGB satellite imagery tiles!")
    
    process_sentinel2_tiles(zip_file, output_dir, tile_size=256, max_tiles=500)
    
    print(f"\nDone! Check the '{output_dir}' directory.")
    print("Try the 'true_rgb' folder - it should look like proper satellite imagery!")

if __name__ == "__main__":
    main()
