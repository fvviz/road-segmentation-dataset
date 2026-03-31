# Demo Prediction Images - Generated Successfully! 🎉

## What Was Created

Demo comparison images have been generated showing predictions from different models on 6 different satellite images.

### Files Created:

1. **`demo_results/comparison_grid.png`** (1.8 MB)
   - A single grid image showing all images side-by-side
   - Each row = one input image
   - Each column = one model (Original, CV-based, SegFormer, FastSeg)
   - Perfect for presentations or papers

2. **`demo_results/comparison_table.html`**
   - Interactive HTML table showing all comparisons
   - Click to view larger images
   - Shows coverage percentages for each model
   - Open in any web browser

3. **`demo_results/demo_images/`** (24 individual images)
   - All original images + predictions from each model
   - Organized by image name
   - Easy to use individually or in presentations

## Results Summary

### Images Processed:
1. `tile_x0_y0.png`
2. `tile_x2048_y1024.png`
3. `tile_x3584_y0.png`
4. `tile_x5120_y768.png`
5. `tile_x6656_y512.png`
6. `tile_x8192_y2816.png`

### Coverage Statistics:

| Image | CV-based | SegFormer | FastSeg |
|-------|----------|-----------|---------|
| tile_x0_y0 | 28.21% | 0.96% | 0.00% |
| tile_x2048_y1024 | 97.21% | 5.45% | 0.00% |
| tile_x3584_y0 | 100.00% | 7.58% | 0.16% |
| tile_x5120_y768 | 100.00% | 20.25% | 5.22% |
| tile_x6656_y512 | 99.91% | 43.39% | 27.09% |
| tile_x8192_y2816 | 98.79% | 0.70% | 0.17% |

## Observations

- **CV-based method**: Shows high coverage (28-100%), may be detecting too many false positives
- **SegFormer**: Variable results (0.7-43%), best on some images with visible roads
- **FastSeg**: Generally low coverage (0-27%), struggles with satellite imagery

## How to View

### Option 1: HTML Table (Recommended)
```bash
open demo_results/comparison_table.html
# Or double-click the file in Finder
```

### Option 2: Grid Image
```bash
open demo_results/comparison_grid.png
```

### Option 3: Individual Images
Browse the `demo_results/demo_images/` folder to see individual predictions.

## Regenerate with Different Images

To generate demos with different images or models:

```bash
# Use specific images
python generate_demo.py --images sentinel2_tiles/true_rgb/tile_x4096_y2560.png sentinel2_tiles/true_rgb/tile_x2048_y2048.png

# Use different number of images
python generate_demo.py --num-images 10

# Use only specific models
python generate_demo.py --models cv segformer

# Custom output directory
python generate_demo.py --output-dir my_demo
```

## Using in Presentations

1. **For slides**: Use `comparison_grid.png` - shows all comparisons at once
2. **For web**: Use `comparison_table.html` - interactive and professional
3. **For detailed analysis**: Use individual images from `demo_images/` folder

## Next Steps

- Fine-tune SegFormer on annotated satellite data for better results
- Adjust CV-based method thresholds to reduce false positives
- Consider ensemble approaches combining multiple models

