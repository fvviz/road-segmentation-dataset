#!/usr/bin/env python3
"""
Fixed satellite imagery extraction - properly handles 16-bit satellite data
"""

import os
import zipfile
import numpy as np
from PIL import Image
import tempfile
import rasterio
from rasterio.windows import Window
from tqdm import tqdm

def extract_and_read_band(zip_path, band_path, temp_dir=None):
    """Extract a single band from zip and return rasterio dataset."""
    if temp_dir is None:
        temp_dir = tempfile.mkdtemp()
    
    # Extract the band file
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        extracted_path = os.path.join(temp_dir, os.path.basename(band_path))
        with zip_file.open(band_path) as source, open(extracted_path, 'wb') as target:
            target.write(source.read())
    
    # Open with rasterio
    dataset = rasterio.open(extracted_path)
    return dataset, extracted_path

def get_band_stats(dataset, sample_size=10000):
    """Get statistics for proper normalization."""
    # Sample random pixels to get good statistics
    height, width = dataset.height, dataset.width
    
    # Sample random points
    np.random.seed(42)
    y_coords = np.random.randint(0, height, sample_size)
    x_coords = np.random.randint(0, width, sample_size)
    
    values = []
    for y, x in zip(y_coords, x_coords):
        try:
            val = dataset.read(1, window=Window(x, y, 1, 1))[0, 0]
            if val > 0:  # Skip zeros (nodata)
                values.append(val)
        except:
            continue
    
    if len(values) == 0:
        return 0, 65535
    
    values = np.array(values)
    p2 = np.percentile(values, 2)
    p98 = np.percentile(values, 98)
    
    return p2, p98

def normalize_band(band, p2, p98):
    """Properly normalize 16-bit satellite data to 8-bit."""
    # Convert to float
    band = band.astype(np.float32)
    
    # Apply normalization
    band = np.clip(band, p2, p98)
    if p98 > p2:
        band = (band - p2) / (p98 - p2) * 255
    else:
        band = np.zeros_like(band)
    
    return band.astype(np.uint8)

def create_natural_color_tile(ds2, ds3, ds4, x, y, tile_size, stats2, stats3, stats4):
    """Create natural color RGB tile from three bands."""
    window = Window(x, y, tile_size, tile_size)
    
    try:
        # Read bands
        band2 = ds2.read(1, window=window)  # Green
        band3 = ds3.read(1, window=window)  # Red  
        band4 = ds4.read(1, window=window)  # NIR
        
        # Normalize each band
        r = normalize_band(band3, *stats3)  # Red band as red
        g = normalize_band(band2, *stats2)  # Green band as green
        b = normalize_band(band2, *stats2)  # Green band as blue (since no blue band)
        
        # Stack into RGB
        rgb = np.dstack([r, g, b])
        return rgb
        
    except Exception as e:
        print(f"Error reading tile at ({x}, {y}): {e}")
        return None

def create_false_color_tile(ds2, ds3, ds4, x, y, tile_size, stats2, stats3, stats4):
    """Create false color RGB tile (NIR-Red-Green)."""
    window = Window(x, y, tile_size, tile_size)
    
    try:
        # Read bands
        band2 = ds2.read(1, window=window)  # Green
        band3 = ds3.read(1, window=window)  # Red  
        band4 = ds4.read(1, window=window)  # NIR
        
        # False color: R=NIR, G=Red, B=Green
        r = normalize_band(band4, *stats4)  # NIR as red
        g = normalize_band(band3, *stats3)  # Red as green
        b = normalize_band(band2, *stats2)  # Green as blue
        
        # Stack into RGB
        rgb = np.dstack([r, g, b])
        return rgb
        
    except Exception as e:
        print(f"Error reading tile at ({x}, {y}): {e}")
        return None

def extract_quality_satellite_tiles(zip_path, output_dir, tile_size=256, max_tiles=20):
    """Extract properly processed satellite tiles."""
    
    # Band paths in the zip
    band2_path = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND2.tif"  # Green
    band3_path = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND3.tif"  # Red
    band4_path = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND4.tif"  # NIR
    
    # Create temp directory
    temp_dir = tempfile.mkdtemp()
    
    try:
        print("Extracting bands from zip...")
        ds2, path2 = extract_and_read_band(zip_path, band2_path, temp_dir)
        ds3, path3 = extract_and_read_band(zip_path, band3_path, temp_dir)
        ds4, path4 = extract_and_read_band(zip_path, band4_path, temp_dir)
        
        print(f"Image dimensions: {ds2.width} x {ds2.height}")
        
        # Get statistics for proper normalization
        print("Computing band statistics...")
        stats2 = get_band_stats(ds2)
        stats3 = get_band_stats(ds3)
        stats4 = get_band_stats(ds4)
        
        print(f"Band statistics:")
        print(f"  Green (BAND2): {stats2}")
        print(f"  Red (BAND3): {stats3}")
        print(f"  NIR (BAND4): {stats4}")
        
        # Create output directories
        natural_dir = os.path.join(output_dir, "natural_color")
        false_dir = os.path.join(output_dir, "false_color")
        os.makedirs(natural_dir, exist_ok=True)
        os.makedirs(false_dir, exist_ok=True)
        
        # Calculate grid
        width, height = ds2.width, ds2.height
        tiles_x = width // tile_size
        tiles_y = height // tile_size
        
        print(f"Extracting {max_tiles} tiles...")
        
        tiles_created = 0
        
        # Extract tiles in a grid pattern
        step_x = max(1, tiles_x // int(np.sqrt(max_tiles)))
        step_y = max(1, tiles_y // int(np.sqrt(max_tiles)))
        
        for y in tqdm(range(0, tiles_y, step_y), desc="Extracting tiles"):
            for x in range(0, tiles_x, step_x):
                if tiles_created >= max_tiles:
                    break
                
                actual_x = x * tile_size
                actual_y = y * tile_size
                
                # Create both natural and false color tiles
                natural_tile = create_natural_color_tile(ds2, ds3, ds4, actual_x, actual_y, tile_size, stats2, stats3, stats4)
                false_tile = create_false_color_tile(ds2, ds3, ds4, actual_x, actual_y, tile_size, stats2, stats3, stats4)
                
                if natural_tile is not None and false_tile is not None:
                    # Save natural color tile
                    filename = f"tile_x{actual_x}_y{actual_y}.png"
                    natural_path = os.path.join(natural_dir, filename)
                    Image.fromarray(natural_tile).save(natural_path)
                    
                    # Save false color tile
                    false_path = os.path.join(false_dir, filename)
                    Image.fromarray(false_tile).save(false_path)
                    
                    tiles_created += 1
                
            if tiles_created >= max_tiles:
                break
        
        print(f"Created {tiles_created} quality satellite tiles!")
        print(f"Natural color tiles: {natural_dir}")
        print(f"False color tiles: {false_dir}")
        
    finally:
        # Clean up
        try:
            ds2.close()
            ds3.close()
            ds4.close()
            os.unlink(path2)
            os.unlink(path3)
            os.unlink(path4)
            os.rmdir(temp_dir)
        except:
            pass

def main():
    zip_file = "R2F16SEP2025074786010300064SSANSTUC00GTDC.zip"
    output_dir = "quality_satellite_tiles"
    
    if not os.path.exists(zip_file):
        print(f"Error: {zip_file} not found!")
        return
    
    print("Extracting QUALITY satellite imagery with proper normalization...")
    
    extract_quality_satellite_tiles(zip_file, output_dir, tile_size=256, max_tiles=15)
    
    print(f"\nDone! Check the '{output_dir}' directory.")
    print("Try the 'natural_color' folder first - it should look like normal satellite imagery!")

if __name__ == "__main__":
    main()

