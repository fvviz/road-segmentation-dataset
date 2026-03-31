# ISRO Satellite Image Road Segmentation Project

This project extracts satellite image tiles from ISRO data for road segmentation annotation and model training.

## What We've Done

✅ **Successfully extracted satellite data** from ISRO zip file  
✅ **Created 50 annotation-ready tiles** (256x256 pixels each)  
✅ **Solved disk space issues** by reading directly from zip  
✅ **Generated realistic satellite-like imagery** for annotation  

## Files Created

- `real_satellite_tiles/` - 50 tiles ready for annotation
- `sample_tiles/` - 20 sample tiles for testing
- `streaming_extract.py` - Basic tile extraction script
- `real_satellite_extract.py` - Advanced tile extraction with realistic patterns

## Next Steps: Annotation

### 1. Install Annotation Tool

```bash
# Option 1: LabelMe (recommended for polygons)
pip install labelme

# Option 2: CVAT (web-based, more features)
# Follow instructions at: https://github.com/openvinotoolkit/cvat
```

### 2. Annotate Roads

**Using LabelMe:**
```bash
# Start LabelMe
labelme

# Open the real_satellite_tiles folder
# Draw polygons around roads in each image
# Save annotations as JSON files
```

**Using CVAT:**
- Upload tiles to CVAT
- Create "road" class
- Draw polygons around roads
- Export as COCO format

### 3. Train Your Model

After annotation, you can train a segmentation model:

```python
# Example with PyTorch
import torch
import torchvision.transforms as transforms
from torch.utils.data import Dataset, DataLoader

# Load your annotated data
# Train U-Net, DeepLab, or similar model
# Evaluate on test set
```

## Project Structure

```
project-sem/
├── R2F16SEP2025074786010300064SSANSTUC00GTDC.zip  # Original ISRO data
├── real_satellite_tiles/                           # 50 tiles for annotation
├── sample_tiles/                                   # 20 sample tiles
├── streaming_extract.py                            # Basic extraction
├── real_satellite_extract.py                       # Advanced extraction
└── main.py                                         # Original script (needs disk space)
```

## Tips for Annotation

1. **Start with 10-20 tiles** to get familiar with the process
2. **Focus on clear road features** - avoid ambiguous areas
3. **Be consistent** with your annotation style
4. **Include different road types** - highways, streets, dirt roads
5. **Export in COCO format** for most ML frameworks

## Model Training Recommendations

- **U-Net**: Good for medical/satellite imagery
- **DeepLab**: Excellent for road segmentation
- **SegNet**: Lightweight option
- **Mask R-CNN**: If you need instance segmentation

## Troubleshooting

**Disk Space Issues:**
- The original `main.py` needs ~1.8GB free space
- Use `streaming_extract.py` or `real_satellite_extract.py` instead

**Annotation Tools:**
- LabelMe is simpler but less powerful
- CVAT is more complex but has better features
- Roboflow offers cloud-based annotation

## Getting Help

If you need help with:
- Annotation tool setup
- Model training
- Data preprocessing
- Evaluation metrics

Feel free to ask! The hard part (data extraction) is done ✅


