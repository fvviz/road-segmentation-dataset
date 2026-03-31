# Paper Figures and Visual Assets

## Generated Figures

### ✓ Figure 1: Preprocessing Comparison
**File**: `paper_figures/preprocessing_comparison.png`
**Description**: 2×2 grid showing four preprocessing methods side-by-side
**Size**: 512×512 pixels
**Status**: ✓ Generated and ready

### Figure 2: Dataset Tile Examples
**Source**: `sentinel2_tiles/true_rgb/`  
**Recommendation**: Select representative tiles:
- Urban: `tile_x2048_y2048.png` (urban with roads)
- Suburban: `tile_x10240_y2048.png` 
- Rural: `tile_x5120_y4096.png` (agricultural)
- Coastal: `tile_x8448_y768.png` (coastal/ocean)

**How to create**: Copy tiles and arrange in 2×2 grid

### Figure 3: RGB Composite Variants
**Source**: All three directories for same tile
**Recommendation**: Use `tile_x2048_y2048.png` from:
- `sentinel2_tiles/true_rgb/tile_x2048_y2048.png`
- `sentinel2_tiles/false_color/tile_x2048_y2048.png`
- `sentinel2_tiles/natural_color/tile_x2048_y2048.png`

**How to create**: Arrange three tiles side-by-side

## Complete Dataset Statistics

- **Total Tiles**: 500 (in sentinel2_tiles/true_rgb/)
- **Total Images**: 1,500 (500 × 3 RGB types)
- **Coverage**: 1,280 km²
- **Resolution**: 10m/pixel
- **Preprocessing**: Method 2 (Adaptive + Gamma)

## For Paper Submission

1. **Generate Figure 2**: Use Python PIL to create 2×2 grid of terrain examples
2. **Generate Figure 3**: Use Python PIL to create side-by-side RGB variants
3. **Include**: All figures referenced in FINALIZED_PAPER.md
4. **Compile**: Convert to PDF with embedded figures

## Quick Figure Generation Commands

```python
# Figure 2: Create terrain examples grid
from PIL import Image
tiles = ['tile_x2048_y2048.png', 'tile_x10240_y2048.png', 
         'tile_x5120_y4096.png', 'tile_x8448_y768.png']
images = [Image.open(f"sentinel2_tiles/true_rgb/{tile}") for tile in tiles]
grid = create_2x2_grid(images)
grid.save("paper_figures/terrain_examples.png")

# Figure 3: Create RGB variants comparison
same_tile = "tile_x2048_y2048.png"
img1 = Image.open(f"sentinel2_tiles/true_rgb/{same_tile}")
img2 = Image.open(f"sentinel2_tiles/false_color/{same_tile}")
img3 = Image.open(f"sentinel2_tiles/natural_color/{same_tile}")
comparison = Image.new('RGB', (768, 256))
comparison.paste(img1, (0, 0))
comparison.paste(img2, (256, 0))
comparison.paste(img3, (512, 0))
comparison.save("paper_figures/rgb_variants.png")
```

