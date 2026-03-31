#!/usr/bin/env python3
"""
Evaluate automated segmentation on dataset without annotations
Tests performance using unsupervised metrics
"""

import os
import numpy as np
from PIL import Image
import json
import cv2
from tqdm import tqdm
import requests
import base64
import io

def evaluate_segmentation(image_path, segmenter):
    """Evaluate segmentation on a single image."""
    # Load image
    image = Image.open(image_path)
    image_array = np.array(image.convert('RGB'))
    
    # Segment
    road_mask, confidence_map, metrics = segmenter.segment_roads(image_array)
    
    return metrics

def evaluate_dataset(dataset_dir, sample_size=50):
    """Evaluate segmentation on dataset."""
    from segmentation_api import RoadSegmenter
    
    segmenter = RoadSegmenter()
    
    # Get sample images
    all_images = [f for f in os.listdir(dataset_dir) if f.endswith('.png')]
    sample_images = np.random.choice(all_images, min(sample_size, len(all_images)), replace=False)
    
    print(f"Evaluating on {len(sample_images)} images...")
    
    all_metrics = []
    
    for img_file in tqdm(sample_images):
        img_path = os.path.join(dataset_dir, img_file)
        try:
            metrics = evaluate_segmentation(img_path, segmenter)
            all_metrics.append(metrics)
        except Exception as e:
            print(f"Error processing {img_file}: {e}")
    
    # Aggregate metrics
    if not all_metrics:
        return None
    
    aggregated = {
        "num_images_evaluated": len(all_metrics),
        "avg_road_coverage_percent": np.mean([m['road_coverage_percent'] for m in all_metrics]),
        "avg_edge_density_percent": np.mean([m['edge_density_percent'] for m in all_metrics]),
        "avg_num_components": np.mean([m['num_road_components'] for m in all_metrics]),
        "avg_road_width_pixels": np.mean([m['avg_road_width_pixels'] for m in all_metrics]),
        "avg_texture_consistency_std": np.mean([m['texture_consistency_std'] for m in all_metrics]),
        "avg_quality_score": np.mean([m['mask_quality_score'] for m in all_metrics]),
    }
    
    # Compute standard deviations
    aggregated.update({
        "std_road_coverage": np.std([m['road_coverage_percent'] for m in all_metrics]),
        "std_quality_score": np.std([m['mask_quality_score'] for m in all_metrics]),
    })
    
    return aggregated

def test_api(base_url="http://localhost:5000"):
    """Test API endpoint."""
    # Use a sample image
    test_image_path = "sentinel2_tiles/true_rgb/tile_x2048_y2048.png"
    
    if not os.path.exists(test_image_path):
        print(f"Test image not found: {test_image_path}")
        return None
    
    # Read and encode image
    with open(test_image_path, 'rb') as f:
        image_data = f.read()
    
    # Test health endpoint
    try:
        response = requests.get(f"{base_url}/health")
        print(f"Health check: {response.json()}")
    except Exception as e:
        print(f"Health check failed: {e}")
        return None
    
    # Test segmentation endpoint
    try:
        files = {'image': open(test_image_path, 'rb')}
        response = requests.post(f"{base_url}/segment", files=files)
        result = response.json()
        
        print("\n=== API Test Results ===")
        print(f"Metrics: {json.dumps(result['metrics'], indent=2)}")
        print(f"Processing time: {result['processing_time_seconds']}s")
        
        return result
    except Exception as e:
        print(f"Segmentation test failed: {e}")
        return None

def main():
    print("=== Automated Segmentation Evaluation ===\n")
    
    # Evaluate on dataset
    dataset_dir = "sentinel2_tiles/true_rgb"
    if os.path.exists(dataset_dir):
        print("Evaluating on IMTSD dataset...")
        results = evaluate_dataset(dataset_dir, sample_size=50)
        
        if results:
            print("\n=== Dataset Evaluation Results ===")
            print(json.dumps(results, indent=2))
            
            # Save results
            with open("segmentation_evaluation_results.json", "w") as f:
                json.dump(results, f, indent=2)
            print("\nResults saved to: segmentation_evaluation_results.json")
    else:
        print(f"Dataset directory not found: {dataset_dir}")
    
    # Test API if running
    print("\n" + "="*50)
    print("Testing API endpoint...")
    test_api()

if __name__ == "__main__":
    main()

