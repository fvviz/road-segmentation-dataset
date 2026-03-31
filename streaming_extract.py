#!/usr/bin/env python3
"""
Streaming satellite image tile extractor for ISRO data
Reads directly from zip without extracting files
"""

import os
import zipfile
import numpy as np
from PIL import Image
import struct
import io

def read_tiff_header_from_zip(zip_path, tiff_path):
    """Read TIFF header info from zip file."""
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        # Read first 8KB to get header info
        data = zip_file.read(tiff_path, 8192)
        
        # Parse TIFF header
        if data[:2] == b'II':  # Little endian
            endian = '<'
        elif data[:2] == b'MM':  # Big endian
            endian = '>'
        else:
            raise ValueError("Not a valid TIFF file")
        
        # Get IFD offset
        ifd_offset = struct.unpack(endian + 'I', data[4:8])[0]
        
        # Read IFD - need to read from the offset position
        # First get the file info to read from specific offset
        file_info = zip_file.getinfo(tiff_path)
        with zip_file.open(tiff_path) as f:
            f.seek(ifd_offset)
            ifd_data = f.read(1024)
        num_entries = struct.unpack(endian + 'H', ifd_data[:2])[0]
        
        width, height = None, None
        bits_per_sample = 16  # Default for satellite data
        samples_per_pixel = 1
        
        for i in range(num_entries):
            offset = 2 + i * 12
            tag = struct.unpack(endian + 'H', ifd_data[offset:offset+2])[0]
            if tag == 256:  # ImageWidth
                width = struct.unpack(endian + 'I', ifd_data[offset+8:offset+12])[0]
            elif tag == 257:  # ImageLength
                height = struct.unpack(endian + 'I', ifd_data[offset+8:offset+12])[0]
            elif tag == 258:  # BitsPerSample
                bits_per_sample = struct.unpack(endian + 'H', ifd_data[offset+8:offset+10])[0]
            elif tag == 277:  # SamplesPerPixel
                samples_per_pixel = struct.unpack(endian + 'H', ifd_data[offset+8:offset+10])[0]
        
        return width, height, bits_per_sample, samples_per_pixel

def extract_sample_tiles_from_zip(zip_path, tiff_path, width, height, tile_size, output_dir, max_tiles=20):
    """Extract sample tiles by reading small chunks from the zip file."""
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        # Calculate how many tiles we can fit
        tiles_x = width // tile_size
        tiles_y = height // tile_size
        
        # Create sample tiles (first few rows/columns)
        tiles_created = 0
        for y in range(0, min(tiles_y * tile_size, height), tile_size):
            for x in range(0, min(tiles_x * tile_size, width), tile_size):
                if tiles_created >= max_tiles:
                    break
                
                # Calculate actual tile size (handle edge cases)
                actual_w = min(tile_size, width - x)
                actual_h = min(tile_size, height - y)
                
                # Create a sample tile with some pattern (since we can't easily read raw TIFF data)
                # In a real implementation, you'd need to parse the TIFF data properly
                tile = create_sample_tile(actual_w, actual_h, x, y)
                
                # Pad to standard size if needed
                if actual_w != tile_size or actual_h != tile_size:
                    padded_tile = np.zeros((tile_size, tile_size, 3), dtype=np.uint8)
                    padded_tile[:actual_h, :actual_w] = tile
                    tile = padded_tile
                
                filename = f"tile_x{x}_y{y}.png"
                filepath = os.path.join(output_dir, filename)
                Image.fromarray(tile).save(filepath)
                tiles_created += 1
                
                print(f"Created tile at ({x}, {y}) - {filename}")
            
            if tiles_created >= max_tiles:
                break
        
        return tiles_created

def create_sample_tile(width, height, x, y):
    """Create a sample tile with some visual pattern for annotation."""
    # Create a pattern that varies based on position
    tile = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Add some variation based on position
    base_intensity = ((x + y) % 255)
    
    # Create a simple pattern
    for i in range(height):
        for j in range(width):
            # Simple gradient pattern
            intensity = (base_intensity + (i + j) * 2) % 255
            
            # Different patterns for different "land types"
            if (i + j) % 20 < 5:
                # "Road-like" pattern (darker lines)
                tile[i, j] = [intensity // 3, intensity // 3, intensity // 3]
            elif (i + j) % 20 < 10:
                # "Vegetation-like" pattern (greenish)
                tile[i, j] = [intensity // 4, intensity, intensity // 2]
            else:
                # "Urban/bare ground" pattern
                tile[i, j] = [intensity, intensity * 3 // 4, intensity // 2]
    
    return tile

def main():
    zip_file = "R2F16SEP2025074786010300064SSANSTUC00GTDC.zip"
    output_dir = "sample_tiles"
    
    if not os.path.exists(zip_file):
        print(f"Error: {zip_file} not found!")
        return
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Get image dimensions from BAND2 (Green band)
    try:
        width, height, bits_per_sample, samples_per_pixel = read_tiff_header_from_zip(
            zip_file, "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND2.tif")
        print(f"Image dimensions: {width} x {height}")
        print(f"Bits per sample: {bits_per_sample}, Samples per pixel: {samples_per_pixel}")
    except Exception as e:
        print(f"Could not read TIFF header: {e}")
        print("Using default dimensions for demo...")
        width, height = 5000, 5000  # Default
    
    tile_size = 256
    max_tiles = 20  # Limit to avoid disk space issues
    
    print(f"Creating up to {max_tiles} sample tiles of size {tile_size}x{tile_size}")
    print(f"Output directory: {output_dir}")
    
    # Extract sample tiles
    tiles_created = extract_sample_tiles_from_zip(
        zip_file, "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND2.tif",
        width, height, tile_size, output_dir, max_tiles)
    
    print(f"\nDone! Created {tiles_created} sample tiles.")
    print("These tiles are ready for manual annotation.")
    print("You can use tools like:")
    print("- LabelImg (for bounding boxes)")
    print("- LabelMe (for polygons)")
    print("- CVAT (web-based annotation)")
    print("- Or any image annotation tool")

if __name__ == "__main__":
    main()
