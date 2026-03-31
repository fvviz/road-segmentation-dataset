#!/usr/bin/env python3
"""
Check what the raw satellite bands actually look like
"""

import os
import zipfile
import numpy as np
from PIL import Image
import tempfile
import rasterio
from rasterio.windows import Window

def extract_and_read_band(zip_path, band_path, temp_dir=None):
    """Extract a single band from zip and return rasterio dataset."""
    if temp_dir is None:
        temp_dir = tempfile.mkdtemp()
    
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        extracted_path = os.path.join(temp_dir, os.path.basename(band_path))
        with zip_file.open(band_path) as source, open(extracted_path, 'wb') as target:
            target.write(source.read())
    
    dataset = rasterio.open(extracted_path)
    return dataset, extracted_path

def create_band_preview(dataset, band_name, output_path, sample_size=1000):
    """Create a preview of a single band."""
    # Read a sample from the center
    center_x = dataset.width // 2
    center_y = dataset.height // 2
    
    window = Window(center_x - sample_size//2, center_y - sample_size//2, sample_size, sample_size)
    
    try:
        data = dataset.read(1, window=window)
        
        # Get statistics
        valid_data = data[data > 0]
        if len(valid_data) > 0:
            p1 = np.percentile(valid_data, 1)
            p99 = np.percentile(valid_data, 99)
            
            # Normalize
            data_norm = np.clip(data, p1, p99)
            if p99 > p1:
                data_norm = (data_norm - p1) / (p99 - p1) * 255
            else:
                data_norm = np.zeros_like(data_norm)
            
            # Convert to grayscale
            data_uint8 = data_norm.astype(np.uint8)
            
            # Save as grayscale
            Image.fromarray(data_uint8, mode='L').save(output_path)
            
            print(f"{band_name}: min={data.min()}, max={data.max()}, p1={p1:.1f}, p99={p99:.1f}")
            return True
        else:
            print(f"{band_name}: No valid data found")
            return False
            
    except Exception as e:
        print(f"Error processing {band_name}: {e}")
        return False

def main():
    zip_file = "R2F16SEP2025074786010300064SSANSTUC00GTDC.zip"
    output_dir = "band_previews"
    
    if not os.path.exists(zip_file):
        print(f"Error: {zip_file} not found!")
        return
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Band paths
    band2_path = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND2.tif"  # Green
    band3_path = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND3.tif"  # Red
    band4_path = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND4.tif"  # NIR
    
    temp_dir = tempfile.mkdtemp()
    
    try:
        print("Extracting and analyzing raw bands...")
        
        # Extract and analyze each band
        ds2, path2 = extract_and_read_band(zip_file, band2_path, temp_dir)
        ds3, path3 = extract_and_read_band(zip_file, band3_path, temp_dir)
        ds4, path4 = extract_and_read_band(zip_file, band4_path, temp_dir)
        
        print(f"Image dimensions: {ds2.width} x {ds2.height}")
        print(f"Data type: {ds2.dtypes[0]}")
        print(f"No data value: {ds2.nodata}")
        
        # Create previews
        print("\nCreating band previews...")
        create_band_preview(ds2, "BAND2 (Green)", os.path.join(output_dir, "band2_green.png"))
        create_band_preview(ds3, "BAND3 (Red)", os.path.join(output_dir, "band3_red.png"))
        create_band_preview(ds4, "BAND4 (NIR)", os.path.join(output_dir, "band4_nir.png"))
        
        print(f"\nBand previews saved to: {output_dir}")
        print("Open these files to see what each band actually looks like.")
        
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

if __name__ == "__main__":
    main()

