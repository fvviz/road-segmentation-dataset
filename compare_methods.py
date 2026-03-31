#!/usr/bin/env python3
"""
Quick comparison script: Compare pretrained models with CV-based method
"""

import os
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))

from pretrained_segmentation import PretrainedRoadSegmenter
from segmentation_api import RoadSegmenter

def compare_methods(image_path):
    """Compare pretrained models with CV-based method."""
    print(f"\n{'='*70}")
    print(f"Comparing Segmentation Methods")
    print(f"Image: {image_path}")
    print('='*70)
    
    # Load image
    image = Image.open(image_path)
    image_array = np.array(image.convert('RGB'))
    
    results = {}
    
    # Test CV-based method
    print("\n1. Testing CV-based method (existing)...")
    cv_segmenter = RoadSegmenter()
    cv_mask, cv_confidence, cv_metrics = cv_segmenter.segment_roads(image_array)
    cv_coverage = np.sum(cv_mask > 0) / cv_mask.size * 100
    results['CV-based'] = cv_coverage
    print(f"   Road Coverage: {cv_coverage:.2f}%")
    
    # Test SegFormer
    print("\n2. Testing SegFormer...")
    try:
        segformer = PretrainedRoadSegmenter(model_type='segformer')
        segformer_mask, _ = segformer.segment_roads(image_array)
        segformer_coverage = np.sum(segformer_mask > 0) / segformer_mask.size * 100
        results['SegFormer'] = segformer_coverage
        print(f"   Road Coverage: {segformer_coverage:.2f}%")
    except Exception as e:
        print(f"   Error: {e}")
        results['SegFormer'] = None
    
    # Test FastSeg
    print("\n3. Testing FastSeg...")
    try:
        fastseg = PretrainedRoadSegmenter(model_type='fastseg')
        fastseg_mask, _ = fastseg.segment_roads(image_array)
        fastseg_coverage = np.sum(fastseg_mask > 0) / fastseg_mask.size * 100
        results['FastSeg'] = fastseg_coverage
        print(f"   Road Coverage: {fastseg_coverage:.2f}%")
    except Exception as e:
        print(f"   Error: {e}")
        results['FastSeg'] = None
    
    # Summary
    print(f"\n{'='*70}")
    print("Summary:")
    print('='*70)
    for method, coverage in results.items():
        if coverage is not None:
            print(f"  {method:15s}: {coverage:6.2f}%")
        else:
            print(f"  {method:15s}: Failed")
    
    # Save comparison
    os.makedirs("comparison_results", exist_ok=True)
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    
    # Save all masks
    Image.fromarray(cv_mask).save(f"comparison_results/{base_name}_cv.png")
    if results['SegFormer']:
        Image.fromarray(segformer_mask).save(f"comparison_results/{base_name}_segformer.png")
    if results['FastSeg']:
        Image.fromarray(fastseg_mask).save(f"comparison_results/{base_name}_fastseg.png")
    
    print(f"\n✅ Results saved to comparison_results/")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Compare segmentation methods')
    parser.add_argument('--image', type=str, 
                       default='sentinel2_tiles/true_rgb/tile_x2048_y2048.png',
                       help='Path to image')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.image):
        print(f"Image not found: {args.image}")
        print("Usage: python compare_methods.py --image path/to/image.png")
        sys.exit(1)
    
    compare_methods(args.image)

