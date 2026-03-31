# pip install rasterio numpy pillow tqdm

import os
import math
import numpy as np
import rasterio
from rasterio.windows import Window
from rasterio.enums import Resampling
from PIL import Image
from tqdm import tqdm
import zipfile
import tempfile

# ==== USER INPUTS ====
ZIP_FILE = "R2F16SEP2025074786010300064SSANSTUC00GTDC.zip"
BAND2_PATH = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND2.tif"  # Green
BAND3_PATH = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND3.tif"  # Red
BAND4_PATH = "R2F16SEP2025074786010300064SSANSTUC00GTDC/BAND4.tif"  # NIR

OUT_DIR = "out_rgb_and_tiles"
TILE_SIZE = 256
NODATA_FRACTION_SKIP = 0.6  # skip tile if >60% nodata/zeros
DOWNSAMPLE_FACTOR_FOR_QUICKLOOK = 8  # creates a smaller preview PNG
# =====================

os.makedirs(OUT_DIR, exist_ok=True)
tiles_dir_false = os.path.join(OUT_DIR, "tiles_falsecolor_432")
tiles_dir_ptrue  = os.path.join(OUT_DIR, "tiles_pseudotrue_322")
os.makedirs(tiles_dir_false, exist_ok=True)
os.makedirs(tiles_dir_ptrue, exist_ok=True)

def read_band_from_zip(zip_path, band_path):
    """Read a GeoTIFF band directly from a zip file without extracting."""
    with zipfile.ZipFile(zip_path, 'r') as zip_file:
        # Extract just this one file to a temporary location
        with tempfile.NamedTemporaryFile(suffix='.tif', delete=False) as temp_file:
            temp_file.write(zip_file.read(band_path))
            temp_path = temp_file.name
    
    # Open the temporary file with rasterio
    ds = rasterio.open(temp_path)
    return ds, temp_path

def cleanup_temp_file(temp_path):
    """Clean up temporary file."""
    try:
        os.unlink(temp_path)
    except:
        pass

# Read bands from zip file
print("Reading bands from zip file...")
ds2, temp2 = read_band_from_zip(ZIP_FILE, BAND2_PATH)
ds3, temp3 = read_band_from_zip(ZIP_FILE, BAND3_PATH) 
ds4, temp4 = read_band_from_zip(ZIP_FILE, BAND4_PATH)

# Basic sanity: dimensions & geotransform should match
assert (ds2.width, ds2.height) == (ds3.width, ds3.height) == (ds4.width, ds4.height), "Band sizes differ!"
width, height = ds2.width, ds2.height

def compute_percentiles_sampled(ds, n_samples=20, band_index=1):
    """Sample windows to estimate robust 2-98 percentiles without reading full image."""
    rng = np.random.default_rng(42)
    vals = []
    for _ in range(n_samples):
        x = int(rng.integers(0, max(1, ds.width  - 1024)))
        y = int(rng.integers(0, max(1, ds.height - 1024)))
        w = min(1024, ds.width  - x)
        h = min(1024, ds.height - y)
        arr = ds.read(band_index, window=Window(x, y, w, h))
        arr = arr[np.isfinite(arr)]
        if arr.size > 0:
            vals.append(arr.ravel())
    if len(vals) == 0:
        # fallback: read a small center window
        w = min(2048, ds.width)
        h = min(2048, ds.height)
        x = (ds.width - w)//2
        y = (ds.height- h)//2
        arr = ds.read(band_index, window=Window(x,y,w,h))
        arr = arr[np.isfinite(arr)]
        vals = [arr.ravel()]
    big = np.concatenate(vals)
    p2, p98 = np.percentile(big, [2, 98])
    if p98 <= p2:
        p2, p98 = float(big.min()), float(big.max())
    return float(p2), float(p98)

# Compute per-band stretches
p2_g, p98_g = compute_percentiles_sampled(ds2)
p2_r, p98_r = compute_percentiles_sampled(ds3)
p2_n, p98_n = compute_percentiles_sampled(ds4)

def stretch_to_byte(arr, p2, p98):
    arr = arr.astype(np.float32)
    arr = (arr - p2) / max(1e-6, (p98 - p2))
    arr = np.clip(arr, 0, 1)
    return (arr * 255).astype(np.uint8)

def save_quicklook(dsR, dsG, dsB, pR, pG, pB, out_png):
    # Read downsampled arrays for preview
    new_w = max(1, dsR.width  // DOWNSAMPLE_FACTOR_FOR_QUICKLOOK)
    new_h = max(1, dsR.height // DOWNSAMPLE_FACTOR_FOR_QUICKLOOK)
    R = dsR.read(1, out_shape=(1, new_h, new_w), resampling=Resampling.bilinear)
    G = dsG.read(1, out_shape=(1, new_h, new_w), resampling=Resampling.bilinear)
    B = dsB.read(1, out_shape=(1, new_h, new_w), resampling=Resampling.bilinear)
    R8 = stretch_to_byte(R, *pR)
    G8 = stretch_to_byte(G, *pG)
    B8 = stretch_to_byte(B, *pB)
    Image.fromarray(np.dstack([R8,G8,B8])).save(out_png)

# ---- Create quicklook PNGs (helpful to sanity-check) ----
# False-color 4-3-2
save_quicklook(ds4, ds3, ds2, (p2_n,p98_n), (p2_r,p98_r), (p2_g,p98_g),
               os.path.join(OUT_DIR, "quicklook_falsecolor_432.png"))
# Pseudo-true 3-2-2
save_quicklook(ds3, ds2, ds2, (p2_r,p98_r), (p2_g,p98_g), (p2_g,p98_g),
               os.path.join(OUT_DIR, "quicklook_pseudotrue_322.png"))

# ---- Tiling into 256×256 PNGs ----
def write_tiles(dsR, dsG, dsB, pR, pG, pB, out_dir):
    cols = math.ceil(width  / TILE_SIZE)
    rows = math.ceil(height / TILE_SIZE)
    total = cols * rows
    t = 0
    for y in tqdm(range(0, height, TILE_SIZE), desc=f"Tiling -> {out_dir}", total=rows):
        for x in range(0, width, TILE_SIZE):
            w = min(TILE_SIZE, width  - x)
            h = min(TILE_SIZE, height - y)
            win = Window(x, y, w, h)
            R = dsR.read(1, window=win)
            G = dsG.read(1, window=win)
            B = dsB.read(1, window=win)

            # detect nodata-ish: raster might not have explicit nodata; treat zeros as nodata rough proxy
            nodata_mask = (R == 0) & (G == 0) & (B == 0)
            if nodata_mask.mean() > NODATA_FRACTION_SKIP:
                continue

            R8 = stretch_to_byte(R, *pR)
            G8 = stretch_to_byte(G, *pG)
            B8 = stretch_to_byte(B, *pB)

            # pad to TILE_SIZE if edge is smaller (keep PNG size consistent)
            if (h != TILE_SIZE) or (w != TILE_SIZE):
                canvas = np.zeros((TILE_SIZE, TILE_SIZE, 3), dtype=np.uint8)
                canvas[:h, :w, 0] = R8
                canvas[:h, :w, 1] = G8
                canvas[:h, :w, 2] = B8
                out = canvas
            else:
                out = np.dstack([R8,G8,B8])

            fname = f"tile_x{x}_y{y}.png"
            Image.fromarray(out).save(os.path.join(out_dir, fname))
            t += 1
    return t

# False-color tiles: R=NIR, G=Red, B=Green
n_false = write_tiles(ds4, ds3, ds2, (p2_n,p98_n), (p2_r,p98_r), (p2_g,p98_g), tiles_dir_false)
# Pseudo-true tiles: R=Red, G=Green, B=Green (stand-in)
n_ptrue = write_tiles(ds3, ds2, ds2, (p2_r,p98_r), (p2_g,p98_g), (p2_g,p98_g), tiles_dir_ptrue)

print("Done.")
print("False-color tiles:", n_false, " -> ", tiles_dir_false)
print("Pseudo-true tiles:", n_ptrue, " -> ", tiles_dir_ptrue)

# Clean up temporary files
print("Cleaning up temporary files...")
cleanup_temp_file(temp2)
cleanup_temp_file(temp3)
cleanup_temp_file(temp4)
ds2.close()
ds3.close()
ds4.close()
print("Cleanup complete!")
