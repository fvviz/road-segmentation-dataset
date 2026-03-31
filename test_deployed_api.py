#!/usr/bin/env python3
"""
Test deployed Road Segmentation API on AWS
"""

import requests
import json
import sys
import os
import base64
from PIL import Image
import io

def test_health(base_url):
    """Test health endpoint."""
    print(f"\n{'='*60}")
    print("Testing Health Endpoint")
    print(f"{'='*60}")
    
    try:
        response = requests.get(f"{base_url}/health", timeout=10)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
        return response.status_code == 200
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

def test_segmentation(base_url, image_path):
    """Test segmentation endpoint."""
    print(f"\n{'='*60}")
    print("Testing Segmentation Endpoint")
    print(f"{'='*60}")
    
    if not os.path.exists(image_path):
        print(f"❌ Image not found: {image_path}")
        return False
    
    try:
        # Upload image
        with open(image_path, 'rb') as f:
            files = {'image': f}
            data = {
                'return_mask': 'true',
                'return_overlay': 'true'
            }
            
            print(f"Uploading: {image_path}")
            response = requests.post(
                f"{base_url}/segment",
                files=files,
                data=data,
                timeout=30
            )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            
            # Print metrics
            print(f"\n{'Metrics':-^60}")
            metrics = result.get('metrics', {})
            for key, value in metrics.items():
                if isinstance(value, float):
                    print(f"  {key}: {value:.2f}")
                else:
                    print(f"  {key}: {value}")
            
            print(f"\nProcessing Time: {result.get('processing_time_seconds', 'N/A')}s")
            
            # Save outputs
            if 'segmentation_mask_base64' in result:
                mask_data = base64.b64decode(result['segmentation_mask_base64'])
                with open('deployed_mask.png', 'wb') as f:
                    f.write(mask_data)
                print("✓ Segmentation mask saved: deployed_mask.png")
            
            if 'overlay_base64' in result:
                overlay_data = base64.b64decode(result['overlay_base64'])
                with open('deployed_overlay.png', 'wb') as f:
                    f.write(overlay_data)
                print("✓ Overlay saved: deployed_overlay.png")
            
            if 'confidence_map_base64' in result:
                confidence_data = base64.b64decode(result['confidence_map_base64'])
                with open('deployed_confidence.png', 'wb') as f:
                    f.write(confidence_data)
                print("✓ Confidence map saved: deployed_confidence.png")
            
            return True
        else:
            print(f"❌ Segmentation failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Segmentation test failed: {e}")
        return False

def test_batch_segmentation(base_url, image_paths):
    """Test batch segmentation endpoint."""
    print(f"\n{'='*60}")
    print("Testing Batch Segmentation Endpoint")
    print(f"{'='*60}")
    
    try:
        # Encode images to base64
        images_b64 = []
        for img_path in image_paths:
            if not os.path.exists(img_path):
                print(f"⚠️  Skipping missing image: {img_path}")
                continue
            
            with open(img_path, 'rb') as f:
                img_data = f.read()
                img_b64 = base64.b64encode(img_data).decode()
                images_b64.append(img_b64)
        
        if not images_b64:
            print("❌ No valid images to process")
            return False
        
        print(f"Processing {len(images_b64)} images...")
        
        response = requests.post(
            f"{base_url}/batch_segment",
            json={'images': images_b64},
            timeout=60
        )
        
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\nTotal Images: {result.get('total_images')}")
            print(f"Total Time: {result.get('total_time_seconds')}s")
            print(f"Avg Time per Image: {result.get('total_time_seconds', 0) / len(images_b64):.2f}s")
            
            # Print summary metrics
            print(f"\n{'Batch Results Summary':-^60}")
            for i, res in enumerate(result.get('results', [])):
                metrics = res.get('metrics', {})
                print(f"\nImage {i+1}:")
                print(f"  Road Coverage: {metrics.get('road_coverage_percent', 0):.2f}%")
                print(f"  Components: {metrics.get('num_road_components', 0)}")
                print(f"  Quality Score: {metrics.get('mask_quality_score', 0):.3f}")
            
            return True
        else:
            print(f"❌ Batch segmentation failed: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Batch test failed: {e}")
        return False

def main():
    if len(sys.argv) < 2:
        print("Usage: python test_deployed_api.py <API_ENDPOINT> [IMAGE_PATH]")
        print("\nExample:")
        print("  python test_deployed_api.py http://my-alb-123.us-east-1.elb.amazonaws.com")
        print("  python test_deployed_api.py http://localhost:5000 sentinel2_tiles/true_rgb/tile_x2048_y2048.png")
        sys.exit(1)
    
    base_url = sys.argv[1].rstrip('/')
    
    # Default test image
    image_path = sys.argv[2] if len(sys.argv) > 2 else "sentinel2_tiles/true_rgb/tile_x2048_y2048.png"
    
    # Find alternative if default doesn't exist
    if not os.path.exists(image_path):
        alt_paths = [
            "sentinel2_tiles/true_rgb/tile_x0_y0.png",
            "test_segmentation_overlay.png",
        ]
        for alt in alt_paths:
            if os.path.exists(alt):
                image_path = alt
                break
    
    print(f"\n{'='*60}")
    print(f"Testing API: {base_url}")
    print(f"{'='*60}")
    
    # Run tests
    health_ok = test_health(base_url)
    
    if health_ok:
        print("\n✓ Health check passed")
        
        # Test single segmentation
        seg_ok = test_segmentation(base_url, image_path)
        
        if seg_ok:
            print("\n✓ Segmentation test passed")
        
        # Test batch (if we have multiple images)
        batch_images = []
        tiles_dir = "sentinel2_tiles/true_rgb"
        if os.path.exists(tiles_dir):
            import glob
            batch_images = glob.glob(os.path.join(tiles_dir, "*.png"))[:3]  # Test with 3 images
        
        if batch_images:
            batch_ok = test_batch_segmentation(base_url, batch_images)
            if batch_ok:
                print("\n✓ Batch segmentation test passed")
    else:
        print("\n❌ Health check failed - API may not be ready")
        sys.exit(1)
    
    print(f"\n{'='*60}")
    print("All Tests Complete!")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()

