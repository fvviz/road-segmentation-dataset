#!/usr/bin/env python3
"""
Simple example: Using pretrained models for road segmentation
"""

import os
import sys
import numpy as np
from PIL import Image

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from pretrained_segmentation import PretrainedRoadSegmenter

def segment_single_image(image_path, model_type='segformer', output_dir='results'):
    """
    Segment a single image using pretrained model.
    
    Args:
        image_path: Path to input image
        model_type: 'segformer', 'fastseg', 'deeplab', or 'sam'
        output_dir: Directory to save results
    """
    print(f"\n{'='*60}")
    print(f"Segmenting: {image_path}")
    print(f"Model: {model_type}")
    print('='*60)
    
    # Load image
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return
    
    image = Image.open(image_path)
    image_array = np.array(image.convert('RGB'))
    print(f"✅ Loaded image: {image_array.shape}")
    
    # Initialize segmenter
    try:
        print(f"Loading {model_type} model...")
        segmenter = PretrainedRoadSegmenter(model_type=model_type)
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        print("\nInstall dependencies with:")
        print("  pip install -r pretrained_requirements.txt")
        return
    
    # Segment roads
    print("Running segmentation...")
    road_mask, confidence_map = segmenter.segment_roads(image_array, return_logits=True)
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    # Get base filename
    base_name = os.path.splitext(os.path.basename(image_path))[0]
    
    # Save mask
    mask_path = os.path.join(output_dir, f"{base_name}_{model_type}_mask.png")
    Image.fromarray(road_mask).save(mask_path)
    print(f"✅ Mask saved: {mask_path}")
    
    # Save overlay
    overlay = image_array.copy()
    overlay[road_mask > 0] = [255, 0, 0]  # Red overlay
    overlay_path = os.path.join(output_dir, f"{base_name}_{model_type}_overlay.png")
    Image.fromarray(overlay).save(overlay_path)
    print(f"✅ Overlay saved: {overlay_path}")
    
    # Save confidence map if available
    if confidence_map is not None:
        conf_path = os.path.join(output_dir, f"{base_name}_{model_type}_confidence.png")
        Image.fromarray(confidence_map).save(conf_path)
        print(f"✅ Confidence map saved: {conf_path}")
    
    # Compute metrics
    road_coverage = np.sum(road_mask > 0) / road_mask.size * 100
    print(f"\n📊 Results:")
    print(f"   Road Coverage: {road_coverage:.2f}%")
    print(f"   Road Pixels: {np.sum(road_mask > 0):,} / {road_mask.size:,}")
    
    return road_mask, overlay


def batch_segment_directory(input_dir, model_type='segformer', output_dir='results', max_images=10):
    """
    Segment multiple images from a directory.
    
    Args:
        input_dir: Directory containing images
        model_type: Model type to use
        output_dir: Output directory
        max_images: Maximum number of images to process (for testing)
    """
    print(f"\n{'='*60}")
    print(f"Batch Segmentation")
    print(f"Input: {input_dir}")
    print(f"Model: {model_type}")
    print(f"Max images: {max_images}")
    print('='*60)
    
    # Find image files
    image_files = [f for f in os.listdir(input_dir) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    image_files = image_files[:max_images]
    
    if not image_files:
        print(f"❌ No images found in {input_dir}")
        return
    
    print(f"Found {len(image_files)} images")
    
    # Initialize segmenter once
    try:
        segmenter = PretrainedRoadSegmenter(model_type=model_type)
    except Exception as e:
        print(f"❌ Error loading model: {e}")
        return
    
    # Process each image
    results = []
    for i, filename in enumerate(image_files, 1):
        print(f"\n[{i}/{len(image_files)}] Processing {filename}...")
        image_path = os.path.join(input_dir, filename)
        
        try:
            mask, overlay = segment_single_image(
                image_path, 
                model_type=model_type,
                output_dir=output_dir
            )
            results.append({
                'filename': filename,
                'success': True
            })
        except Exception as e:
            print(f"❌ Error processing {filename}: {e}")
            results.append({
                'filename': filename,
                'success': False,
                'error': str(e)
            })
    
    # Summary
    successful = sum(1 for r in results if r['success'])
    print(f"\n{'='*60}")
    print(f"Batch Processing Complete")
    print(f"  Successful: {successful}/{len(results)}")
    print(f"  Output directory: {output_dir}")
    print('='*60)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Segment roads using pretrained models')
    parser.add_argument('--image', type=str, help='Path to single image')
    parser.add_argument('--directory', type=str, help='Directory containing images')
    parser.add_argument('--model', type=str, default='segformer',
                       choices=['segformer', 'fastseg', 'deeplab', 'sam'],
                       help='Model type to use')
    parser.add_argument('--output', type=str, default='results',
                       help='Output directory')
    parser.add_argument('--max-images', type=int, default=10,
                       help='Maximum images to process (for batch mode)')
    
    args = parser.parse_args()
    
    if args.image:
        # Single image mode
        segment_single_image(args.image, args.model, args.output)
    elif args.directory:
        # Batch mode
        batch_segment_directory(args.directory, args.model, args.output, args.max_images)
    else:
        # Default: test on sample image
        sample_image = "sentinel2_tiles/true_rgb/tile_x2048_y2048.png"
        if os.path.exists(sample_image):
            segment_single_image(sample_image, args.model, args.output)
        else:
            print("Usage:")
            print("  python example_pretrained.py --image path/to/image.png")
            print("  python example_pretrained.py --directory path/to/images/")
            print("\nOr install dependencies and run:")
            print("  python pretrained_segmentation.py")


