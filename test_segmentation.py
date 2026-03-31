#!/usr/bin/env python3
"""Quick test of segmentation API"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from segmentation_api import RoadSegmenter
from PIL import Image
import numpy as np

def test_segmentation():
    """Test segmentation on a sample image."""
    print("Testing automated segmentation...")
    
    # Try to find a sample image
    test_image_path = "sentinel2_tiles/true_rgb/tile_x2048_y2048.png"
    
    if not os.path.exists(test_image_path):
        print(f"Sample image not found: {test_image_path}")
        print("Using a synthetic test image instead...")
        
        # Create synthetic test image
        test_image = np.random.randint(0, 255, (256, 256, 3), dtype=np.uint8)
        # Add some "road-like" features
        test_image[120:136, :] = [50, 50, 50]  # Horizontal road
        test_image[:, 120:136] = [50, 50, 50]  # Vertical road
    else:
        image = Image.open(test_image_path)
        test_image = np.array(image.convert('RGB'))
    
    # Initialize segmenter
    segmenter = RoadSegmenter()
    
    # Perform segmentation
    print("Running segmentation...")
    road_mask, confidence_map, metrics = segmenter.segment_roads(test_image)
    
    # Display results
    print("\n=== Segmentation Results ===")
    print(f"Road Coverage: {metrics['road_coverage_percent']:.2f}%")
    print(f"Edge Density: {metrics['edge_density_percent']:.2f}%")
    print(f"Number of Components: {metrics['num_road_components']}")
    print(f"Average Road Width: {metrics['avg_road_width_pixels']:.2f} pixels")
    print(f"Quality Score: {metrics['mask_quality_score']:.3f}")
    
    # Save results
    mask_image = Image.fromarray(road_mask)
    mask_image.save("test_segmentation_mask.png")
    print("\nSegmentation mask saved to: test_segmentation_mask.png")
    
    # Create overlay
    overlay = test_image.copy()
    overlay[road_mask > 0] = [255, 0, 0]  # Red overlay
    overlay_image = Image.fromarray(overlay)
    overlay_image.save("test_segmentation_overlay.png")
    print("Overlay saved to: test_segmentation_overlay.png")
    
    print("\n✅ Segmentation test completed successfully!")

if __name__ == "__main__":
    test_segmentation()

