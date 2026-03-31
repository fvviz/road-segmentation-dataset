#!/usr/bin/env python3
"""
Extract REAL satellite imagery tiles from ISRO data
This reads the actual TIFF data from the zip file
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

def create_rgb_tile(ds2, ds3, ds4, x, y, tile_size):
    """Create RGB tile from three bands."""
    # Read the tile from each band
    window = Window(x, y, tile_size, tile_size)
    
    try:
        band2 = ds2.read(1, window=window)  # Green
        band3 = ds3.read(1, window=window)  # Red  
        band4 = ds4.read(1, window=window)  # NIR
        
        # Convert to RGB (using NIR as red for false color)
        # For natural color: R=band3, G=band2, B=band2 (since we don't have blue)
        # For false color: R=band4, G=band3, B=band2
        
        # Normalize to 0-255 range
        def normalize_band(band):
            band = band.astype(np.float32)
            # Remove outliers
            p2, p98 = np.percentile(band[band > 0], [2, 98])
            band = np.clip(band, p2, p98)
            # Scale to 0-255
            if p98 > p2:
                band = (band - p2) / (p98 - p2) * 255
            else:
                band = np.zeros_like(band)
            return band.astype(np.uint8)
        
        r = normalize_band(band4)  # NIR as red (false color)
        g = normalize_band(band3)  # Red as green
        b = normalize_band(band2)  # Green as blue
        
        # Stack into RGB
        rgb = np.dstack([r, g, b])
        return rgb
        
    except Exception as e:
        print(f"Error reading tile at ({x}, {y}): {e}")
        return None

def extract_real_satellite_tiles(zip_path, output_dir, tile_size=256, max_tiles=50):
    """Extract real satellite tiles from ISRO data."""
    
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
        
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Calculate grid
        width, height = ds2.width, ds2.height
        tiles_x = width // tile_size
        tiles_y = height // tile_size
        
        print(f"Extracting {max_tiles} tiles from {tiles_x * tiles_y} possible tiles...")
        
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
                
                # Create RGB tile
                rgb_tile = create_rgb_tile(ds2, ds3, ds4, actual_x, actual_y, tile_size)
                
                if rgb_tile is not None:
                    # Save tile
                    filename = f"tile_x{actual_x}_y{actual_y}.png"
                    filepath = os.path.join(output_dir, filename)
                    Image.fromarray(rgb_tile).save(filepath)
                    tiles_created += 1
                
            if tiles_created >= max_tiles:
                break
        
        print(f"Created {tiles_created} real satellite tiles!")
        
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
    output_dir = "real_satellite_tiles_actual"
    
    if not os.path.exists(zip_file):
        print(f"Error: {zip_file} not found!")
        return
    
    print("Extracting REAL satellite imagery from ISRO data...")
    print("This will create actual satellite tiles, not synthetic patterns.")
    
    extract_real_satellite_tiles(zip_file, output_dir, tile_size=256, max_tiles=30)
    
    print(f"\nDone! Check the '{output_dir}' directory for real satellite tiles.")
    print("These are actual satellite images ready for road annotation!")

if __name__ == "__main__":
    main()

