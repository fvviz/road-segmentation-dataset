#!/usr/bin/env python3
"""
Pretrained Road Segmentation Models for Satellite Imagery
Provides multiple pretrained model options for segmenting roads in Sentinel-2 tiles.
"""

import os
import numpy as np
from PIL import Image
import warnings
warnings.filterwarnings('ignore')

class PretrainedRoadSegmenter:
    """
    Wrapper for various pretrained road segmentation models.
    Supports multiple models that can be used for satellite imagery.
    """
    
    def __init__(self, model_type='segformer'):
        """
        Initialize pretrained segmenter.
        
        Args:
            model_type: 'segformer', 'fastseg', 'deeplab', or 'sam'
        """
        self.model_type = model_type
        self.model = None
        self.processor = None
        self._load_model()
    
    def _load_model(self):
        """Load the specified pretrained model."""
        print(f"Loading {self.model_type} model...")
        
        if self.model_type == 'segformer':
            self._load_segformer()
        elif self.model_type == 'fastseg':
            self._load_fastseg()
        elif self.model_type == 'deeplab':
            self._load_deeplab()
        elif self.model_type == 'sam':
            self._load_sam()
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
        
        print(f"✅ {self.model_type} model loaded successfully!")
    
    def _load_segformer(self):
        """Load SegFormer model from Hugging Face."""
        try:
            from transformers import SegformerImageProcessor, SegformerForSemanticSegmentation
            import torch
            
            # SegFormer-B0 (lightweight) trained on Cityscapes
            # Note: Trained on street scenes, but can adapt to satellite imagery
            model_name = "nvidia/segformer-b0-finetuned-cityscapes-640-1280"
            
            self.processor = SegformerImageProcessor.from_pretrained(model_name)
            self.model = SegformerForSemanticSegmentation.from_pretrained(model_name)
            self.model.eval()
            
            # Check if GPU available
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)
            
            print(f"  Using device: {self.device}")
            print("  Note: Model trained on Cityscapes. May need fine-tuning for optimal satellite results.")
            
        except ImportError:
            raise ImportError(
                "SegFormer requires transformers and torch. Install with:\n"
                "pip install transformers torch"
            )
    
    def _load_fastseg(self):
        """Load FastSeg model."""
        try:
            import fastseg
            
            # FastSeg MobileNetV3 trained on Cityscapes
            self.model = fastseg.MobileV3Large.from_pretrained()
            self.model.eval()
            
            print("  Note: Model trained on Cityscapes street scenes.")
            
        except ImportError:
            raise ImportError(
                "FastSeg requires fastseg. Install with:\n"
                "pip install fastseg"
            )
    
    def _load_deeplab(self):
        """Load DeepLabV3+ model."""
        try:
            import torch
            from torchvision.models.segmentation import deeplabv3_resnet50
            
            # DeepLabV3+ pretrained on COCO (can be adapted)
            self.model = deeplabv3_resnet50(pretrained=True)
            self.model.eval()
            
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)
            
            print(f"  Using device: {self.device}")
            print("  Note: Model trained on COCO. Road class may not be optimal.")
            
        except ImportError:
            raise ImportError(
                "DeepLab requires torch and torchvision. Install with:\n"
                "pip install torch torchvision"
            )
    
    def _load_sam(self):
        """Load Segment Anything Model (SAM)."""
        try:
            from segment_anything import sam_model_registry, SamPredictor
            import torch
            
            # SAM ViT-H (largest model) or SAM ViT-B (base)
            model_type = "vit_h"  # Options: "vit_h", "vit_l", "vit_b"
            checkpoint_url = "https://dl.fbaipublicfiles.com/segment-anything/sam_vit_h_4b8939.pth"
            
            # Check if checkpoint exists
            checkpoint_path = "sam_checkpoints/sam_vit_h_4b8939.pth"
            
            if not os.path.exists(checkpoint_path):
                print(f"  ⚠️  SAM checkpoint not found at {checkpoint_path}")
                print(f"  Download from: {checkpoint_url}")
                print("  Then create sam_checkpoints/ directory and place checkpoint there.")
                raise FileNotFoundError("SAM checkpoint not found")
            
            self.model = sam_model_registry[model_type](checkpoint=checkpoint_path)
            self.predictor = SamPredictor(self.model)
            
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model.to(self.device)
            
            print(f"  Using device: {self.device}")
            print("  Note: SAM requires prompts (points/boxes) for segmentation.")
            
        except ImportError:
            raise ImportError(
                "SAM requires segment-anything. Install with:\n"
                "pip install git+https://github.com/facebookresearch/segment-anything.git"
            )
    
    def segment_roads(self, image_array, return_logits=False):
        """
        Segment roads from satellite imagery.
        
        Args:
            image_array: numpy array (H, W, 3) RGB image
            return_logits: if True, return raw logits/probabilities
        
        Returns:
            road_mask: binary mask (H, W) with 255 for roads, 0 for background
            confidence_map: confidence scores (optional)
        """
        if self.model_type == 'segformer':
            return self._segment_segformer(image_array, return_logits)
        elif self.model_type == 'fastseg':
            return self._segment_fastseg(image_array, return_logits)
        elif self.model_type == 'deeplab':
            return self._segment_deeplab(image_array, return_logits)
        elif self.model_type == 'sam':
            return self._segment_sam(image_array, return_logits)
    
    def _segment_segformer(self, image_array, return_logits):
        """Segment using SegFormer."""
        import torch
        
        # Preprocess image
        inputs = self.processor(images=image_array, return_tensors="pt")
        inputs = {k: v.to(self.device) for k, v in inputs.items()}
        
        # Run inference
        with torch.no_grad():
            outputs = self.model(**inputs)
            logits = outputs.logits
        
        # Upsample logits to original image size
        upsampled_logits = torch.nn.functional.interpolate(
            logits,
            size=image_array.shape[:2],
            mode="bilinear",
            align_corners=False
        )
        
        # Get predictions
        pred = upsampled_logits[0].argmax(dim=0).cpu().numpy()
        
        # Cityscapes classes: 0=road, 1=sidewalk, 2=building, etc.
        # For satellite imagery, road class is 0
        road_mask = (pred == 0).astype(np.uint8) * 255
        
        if return_logits:
            confidence = torch.softmax(upsampled_logits[0], dim=0)[0].cpu().numpy()
            confidence_map = (confidence * 255).astype(np.uint8)
            return road_mask, confidence_map
        
        return road_mask, None
    
    def _segment_fastseg(self, image_array, return_logits):
        """Segment using FastSeg."""
        import torch
        from torchvision import transforms
        
        # Preprocess
        transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.Resize((512, 512)),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
        image_tensor = transform(image_array).unsqueeze(0)
        
        # Run inference
        with torch.no_grad():
            output = self.model(image_tensor)
            pred = output.argmax(dim=1).squeeze().numpy()
        
        # Resize back to original size
        pred_resized = Image.fromarray(pred.astype(np.uint8))
        pred_resized = pred_resized.resize(image_array.shape[:2][::-1], Image.NEAREST)
        pred = np.array(pred_resized)
        
        # FastSeg classes: 0=road, 1=sidewalk, etc.
        road_mask = (pred == 0).astype(np.uint8) * 255
        
        if return_logits:
            # Get confidence from softmax
            probs = torch.softmax(output, dim=1)[0, 0].numpy()
            probs_resized = Image.fromarray(probs)
            probs_resized = probs_resized.resize(image_array.shape[:2][::-1], Image.BILINEAR)
            confidence_map = (np.array(probs_resized) * 255).astype(np.uint8)
            return road_mask, confidence_map
        
        return road_mask, None
    
    def _segment_deeplab(self, image_array, return_logits):
        """Segment using DeepLabV3+."""
        import torch
        import torchvision.transforms as transforms
        
        # Preprocess
        transform = transforms.Compose([
            transforms.ToPILImage(),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])
        
        image_tensor = transform(image_array).unsqueeze(0).to(self.device)
        
        # Run inference
        with torch.no_grad():
            output = self.model(image_tensor)['out']
            pred = output.argmax(dim=1).squeeze().cpu().numpy()
        
        # COCO classes: roads may not be a specific class
        # Use class 0 (background) or try to identify road-like regions
        # This is a limitation - DeepLab may not have a road class
        road_mask = (pred == 0).astype(np.uint8) * 255
        
        if return_logits:
            probs = torch.softmax(output, dim=1)[0, 0].cpu().numpy()
            confidence_map = (probs * 255).astype(np.uint8)
            return road_mask, confidence_map
        
        return road_mask, None
    
    def _segment_sam(self, image_array, return_logits):
        """Segment using SAM (requires prompts)."""
        # Set image
        self.predictor.set_image(image_array)
        
        # For automated road detection, we can use center points or grid sampling
        # This is a simplified approach - SAM works best with manual prompts
        h, w = image_array.shape[:2]
        
        # Sample points in a grid (can be improved with edge detection)
        points = []
        for y in range(h // 4, h, h // 4):
            for x in range(w // 4, w, w // 4):
                points.append([x, y])
        
        # Convert to numpy array
        input_points = np.array(points)
        input_labels = np.ones(len(points))  # Assume all are foreground
        
        # Predict
        masks, scores, _ = self.predictor.predict(
            point_coords=input_points,
            point_labels=input_labels,
            multimask_output=False
        )
        
        # Combine masks
        road_mask = masks[0].astype(np.uint8) * 255
        
        if return_logits:
            confidence_map = (scores[0] * 255).astype(np.uint8)
            return road_mask, confidence_map
        
        return road_mask, None


def test_pretrained_models():
    """Test pretrained models on a sample image."""
    print("=" * 60)
    print("Testing Pretrained Road Segmentation Models")
    print("=" * 60)
    
    # Load a sample image
    test_image_path = "sentinel2_tiles/true_rgb/tile_x2048_y2048.png"
    
    if not os.path.exists(test_image_path):
        print(f"⚠️  Sample image not found: {test_image_path}")
        print("   Please provide a valid image path.")
        return
    
    image = Image.open(test_image_path)
    image_array = np.array(image.convert('RGB'))
    
    print(f"\n📸 Loaded image: {test_image_path}")
    print(f"   Size: {image_array.shape}")
    
    # Test different models
    models_to_test = ['segformer', 'fastseg', 'deeplab']  # Add more as needed
    
    for model_type in models_to_test:
        print(f"\n{'='*60}")
        print(f"Testing {model_type.upper()} model")
        print('='*60)
        
        try:
            segmenter = PretrainedRoadSegmenter(model_type=model_type)
            
            print("Running segmentation...")
            road_mask, confidence_map = segmenter.segment_roads(image_array)
            
            # Save results
            output_dir = "pretrained_segmentation_results"
            os.makedirs(output_dir, exist_ok=True)
            
            mask_path = f"{output_dir}/{model_type}_mask.png"
            Image.fromarray(road_mask).save(mask_path)
            print(f"✅ Mask saved to: {mask_path}")
            
            # Create overlay
            overlay = image_array.copy()
            overlay[road_mask > 0] = [255, 0, 0]  # Red overlay
            overlay_path = f"{output_dir}/{model_type}_overlay.png"
            Image.fromarray(overlay).save(overlay_path)
            print(f"✅ Overlay saved to: {overlay_path}")
            
            # Compute metrics
            road_coverage = np.sum(road_mask > 0) / road_mask.size * 100
            print(f"📊 Road Coverage: {road_coverage:.2f}%")
            
        except Exception as e:
            print(f"❌ Error with {model_type}: {str(e)}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    print("""
    Pretrained Road Segmentation Models for Satellite Imagery
    ==========================================================
    
    Available Models:
    1. SegFormer (nvidia/segformer-b0-finetuned-cityscapes-640-1280)
       - Transformer-based, lightweight
       - Trained on Cityscapes (street scenes)
       - Requires: transformers, torch
       
    2. FastSeg (MobileNetV3)
       - Fast, lightweight
       - Trained on Cityscapes
       - Requires: fastseg
       
    3. DeepLabV3+ (ResNet50)
       - Deep learning segmentation
       - Trained on COCO
       - Requires: torch, torchvision
       
    4. SAM (Segment Anything Model)
       - Meta's general segmentation model
       - Requires prompts (points/boxes)
       - Requires: segment-anything, checkpoint download
       
    Usage:
        segmenter = PretrainedRoadSegmenter(model_type='segformer')
        road_mask, confidence = segmenter.segment_roads(image_array)
    
    Note: These models are trained on street scenes/COCO, not satellite imagery.
    For best results, consider fine-tuning on satellite road data.
    """)
    
    test_pretrained_models()

