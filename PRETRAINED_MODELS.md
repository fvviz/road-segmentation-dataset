# Pretrained Road Segmentation Models for Satellite Imagery

This document describes available pretrained models that can be used for road segmentation on Sentinel-2 satellite imagery tiles.

## 🎯 Available Models

### 1. **SegFormer** (Recommended ⭐)

**Model**: `nvidia/segformer-b0-finetrained-cityscapes-640-1280`

**Pros**:
- ✅ Transformer-based architecture (state-of-the-art)
- ✅ Lightweight (B0 variant)
- ✅ Good generalization capability
- ✅ Easy to fine-tune

**Cons**:
- ⚠️ Trained on Cityscapes (street scenes), not satellite imagery
- ⚠️ May need fine-tuning for optimal satellite results

**Installation**:
```bash
pip install transformers torch torchvision
```

**Usage**:
```python
from pretrained_segmentation import PretrainedRoadSegmenter

segmenter = PretrainedRoadSegmenter(model_type='segformer')
road_mask, confidence = segmenter.segment_roads(image_array)
```

**Model Size**: ~13 MB

**Inference Speed**: ~0.5-1s per 256×256 image (CPU), ~0.1s (GPU)

---

### 2. **FastSeg** (Lightweight Option)

**Model**: MobileNetV3-Large pretrained on Cityscapes

**Pros**:
- ✅ Very fast inference
- ✅ Small model size
- ✅ Good for real-time applications

**Cons**:
- ⚠️ Lower accuracy than SegFormer
- ⚠️ Trained on street scenes

**Installation**:
```bash
pip install fastseg
```

**Usage**:
```python
segmenter = PretrainedRoadSegmenter(model_type='fastseg')
road_mask, confidence = segmenter.segment_roads(image_array)
```

**Model Size**: ~5 MB

**Inference Speed**: ~0.1-0.2s per 256×256 image (CPU)

---

### 3. **DeepLabV3+** (ResNet50 Backbone)

**Model**: DeepLabV3+ with ResNet50, pretrained on COCO

**Pros**:
- ✅ Well-established architecture
- ✅ Good feature extraction

**Cons**:
- ⚠️ No specific road class (trained on COCO)
- ⚠️ Less optimal for road segmentation
- ⚠️ Larger model size

**Installation**:
```bash
pip install torch torchvision
```

**Usage**:
```python
segmenter = PretrainedRoadSegmenter(model_type='deeplab')
road_mask, confidence = segmenter.segment_roads(image_array)
```

**Model Size**: ~150 MB

**Inference Speed**: ~0.5-1s per 256×256 image (CPU), ~0.1s (GPU)

---

### 4. **SAM (Segment Anything Model)** (Advanced)

**Model**: Meta's Segment Anything Model (ViT-H)

**Pros**:
- ✅ Very general segmentation capability
- ✅ Works on any image
- ✅ Can use prompts (points/boxes)

**Cons**:
- ⚠️ Requires manual checkpoint download (~2.4 GB)
- ⚠️ Needs prompts for best results
- ⚠️ Not specifically trained for roads

**Installation**:
```bash
pip install git+https://github.com/facebookresearch/segment-anything.git
# Download checkpoint from:
# https://dl.fbaipublicfiles.com/segment-anything/sam_vit_h_4b8939.pth
# Place in sam_checkpoints/ directory
```

**Usage**:
```python
segmenter = PretrainedRoadSegmenter(model_type='sam')
road_mask, confidence = segmenter.segment_roads(image_array)
```

**Model Size**: ~2.4 GB

**Inference Speed**: ~2-5s per 256×256 image (GPU recommended)

---

## 📊 Model Comparison

| Model | Accuracy* | Speed (CPU) | Speed (GPU) | Size | Ease of Use |
|-------|-----------|-------------|-------------|------|-------------|
| SegFormer | ⭐⭐⭐⭐ | Medium | Fast | Small | Easy |
| FastSeg | ⭐⭐⭐ | Fast | Very Fast | Tiny | Easy |
| DeepLabV3+ | ⭐⭐⭐ | Medium | Fast | Large | Easy |
| SAM | ⭐⭐⭐⭐ | Slow | Medium | Very Large | Medium |

*Accuracy on satellite imagery (estimated, models trained on street scenes)

---

## 🚀 Quick Start

### Install Dependencies

```bash
pip install -r pretrained_requirements.txt
```

### Test on Sample Image

```bash
python pretrained_segmentation.py
```

This will:
1. Load a sample tile from `sentinel2_tiles/true_rgb/`
2. Test SegFormer and FastSeg models
3. Save results to `pretrained_segmentation_results/`

### Use in Your Code

```python
from pretrained_segmentation import PretrainedRoadSegmenter
from PIL import Image
import numpy as np

# Load image
image = Image.open("sentinel2_tiles/true_rgb/tile_x2048_y2048.png")
image_array = np.array(image.convert('RGB'))

# Initialize segmenter
segmenter = PretrainedRoadSegmenter(model_type='segformer')

# Segment roads
road_mask, confidence_map = segmenter.segment_roads(image_array)

# Save results
Image.fromarray(road_mask).save("road_mask.png")

# Create overlay
overlay = image_array.copy()
overlay[road_mask > 0] = [255, 0, 0]  # Red overlay
Image.fromarray(overlay).save("overlay.png")
```

---

## ⚠️ Important Notes

### Model Limitations

1. **Domain Gap**: All these models are trained on street scenes (Cityscapes) or natural images (COCO), not satellite imagery. There is a significant domain gap:
   - **Street scenes**: Ground-level, perspective view, high resolution
   - **Satellite imagery**: Top-down view, lower resolution, different lighting

2. **Expected Performance**: 
   - Will detect some roads, but may miss many
   - May have false positives (other linear features)
   - May not work well on rural/unpaved roads

3. **Recommendation**: For production use, consider:
   - Fine-tuning on satellite road data
   - Using models trained on SpaceNet/DeepGlobe datasets
   - Training your own model on annotated Sentinel-2 tiles

### Improving Results

1. **Fine-tuning**: Fine-tune SegFormer on your annotated satellite tiles
2. **Post-processing**: Apply morphological operations, filtering
3. **Ensemble**: Combine multiple models
4. **Domain Adaptation**: Use domain adaptation techniques

---

## 🔧 Integration with Existing API

You can integrate pretrained models into `segmentation_api.py`:

```python
from pretrained_segmentation import PretrainedRoadSegmenter

class RoadSegmenter:
    def __init__(self, use_pretrained=True):
        if use_pretrained:
            self.pretrained = PretrainedRoadSegmenter(model_type='segformer')
        else:
            # Use existing CV methods
            pass
    
    def segment_roads(self, image_array):
        if hasattr(self, 'pretrained'):
            return self.pretrained.segment_roads(image_array)
        else:
            # Fallback to CV methods
            pass
```

---

## 📚 Additional Resources

### Models Trained on Satellite Imagery

Unfortunately, publicly available pretrained models specifically for satellite road segmentation are limited. Consider:

1. **SpaceNet Models**: 
   - SpaceNet Challenge winners often release models
   - Check: https://github.com/SpaceNetChallenge

2. **DeepGlobe**:
   - Road extraction challenge dataset
   - Check: https://competitions.codalab.org/competitions/18467

3. **Train Your Own**:
   - Annotate your 500 tiles
   - Fine-tune SegFormer or train U-Net
   - Best results for your specific use case

### Fine-tuning Guide

To fine-tune SegFormer on satellite imagery:

```python
from transformers import SegformerForSemanticSegmentation, Trainer, TrainingArguments

# Load model
model = SegformerForSemanticSegmentation.from_pretrained(
    "nvidia/segformer-b0-finetuned-cityscapes-640-1280"
)

# Prepare your dataset (annotated tiles)
# ... dataset preparation code ...

# Fine-tune
training_args = TrainingArguments(
    output_dir="./results",
    num_train_epochs=10,
    per_device_train_batch_size=4,
    learning_rate=1e-5,
)

trainer = Trainer(
    model=model,
    args=training_args,
    train_dataset=train_dataset,
)

trainer.train()
```

---

## 🎯 Recommendations

**For Quick Testing**: Use **FastSeg** (fast, easy)

**For Best Results**: Use **SegFormer** (better accuracy, still fast)

**For Production**: Fine-tune **SegFormer** on annotated satellite tiles

**For Research**: Try **SAM** with road-specific prompts

---

## 📞 Support

If you encounter issues:
1. Check model installation
2. Verify image format (RGB, uint8)
3. Check GPU availability for faster inference
4. Consider fine-tuning for better results


