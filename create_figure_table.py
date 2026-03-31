#!/usr/bin/env python3
"""
Create matplotlib figure table showing predictions from different models
"""

import os
import sys
import numpy as np
from PIL import Image
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

sys.path.insert(0, os.path.dirname(__file__))

from pretrained_segmentation import PretrainedRoadSegmenter
from segmentation_api import RoadSegmenter

def create_overlay(original, mask, color=(255, 0, 0), alpha=0.5):
    """Create overlay visualization."""
    overlay = original.copy()
    mask_bool = mask > 0
    
    overlay_array = np.array(overlay)
    overlay_array[mask_bool] = (
        overlay_array[mask_bool] * (1 - alpha) + 
        np.array(color) * alpha
    ).astype(np.uint8)
    
    return overlay_array

def process_image_for_display(image_path, models):
    """Process image and return results for display."""
    image = Image.open(image_path)
    image_array = np.array(image.convert('RGB'))
    
    results = {
        'original': image_array,
        'filename': os.path.basename(image_path)
    }
    
    # CV-based method
    if 'cv' in models:
        try:
            cv_segmenter = RoadSegmenter()
            cv_mask, cv_confidence, cv_metrics = cv_segmenter.segment_roads(image_array)
            cv_coverage = np.sum(cv_mask > 0) / cv_mask.size * 100
            cv_overlay = create_overlay(image_array, cv_mask, color=(255, 0, 0), alpha=0.5)
            results['cv'] = cv_overlay
            results['cv_coverage'] = cv_coverage
        except Exception as e:
            print(f"CV Error for {image_path}: {e}")
            results['cv'] = None
    
    # SegFormer
    if 'segformer' in models:
        try:
            segformer = PretrainedRoadSegmenter(model_type='segformer')
            segformer_mask, _ = segformer.segment_roads(image_array)
            segformer_coverage = np.sum(segformer_mask > 0) / segformer_mask.size * 100
            segformer_overlay = create_overlay(image_array, segformer_mask, color=(0, 255, 0), alpha=0.5)
            results['segformer'] = segformer_overlay
            results['segformer_coverage'] = segformer_coverage
        except Exception as e:
            print(f"SegFormer Error for {image_path}: {e}")
            results['segformer'] = None
    
    # FastSeg
    if 'fastseg' in models:
        try:
            fastseg_model = PretrainedRoadSegmenter(model_type='fastseg')
            fastseg_mask, _ = fastseg_model.segment_roads(image_array)
            fastseg_coverage = np.sum(fastseg_mask > 0) / fastseg_mask.size * 100
            fastseg_overlay = create_overlay(image_array, fastseg_mask, color=(0, 0, 255), alpha=0.5)
            results['fastseg'] = fastseg_overlay
            results['fastseg_coverage'] = fastseg_coverage
        except Exception as e:
            print(f"FastSeg Error for {image_path}: {e}")
            results['fastseg'] = None
    
    return results

def create_matplotlib_figure(image_paths, models=['cv', 'segformer', 'fastseg'], output_path='demo_figure.png'):
    """Create matplotlib figure table."""
    
    # Process all images
    print("Processing images...")
    all_results = []
    for image_path in image_paths:
        print(f"  Processing {os.path.basename(image_path)}...")
        results = process_image_for_display(image_path, models)
        all_results.append(results)
    
    # Determine grid size
    num_images = len(all_results)
    num_cols = 1 + len(models)  # Original + models
    num_rows = num_images + 1  # Images + header row
    
    # Create figure with appropriate size
    fig = plt.figure(figsize=(4 * num_cols, 4 * num_rows))
    gs = gridspec.GridSpec(num_rows, num_cols, figure=fig, 
                          hspace=0.15, wspace=0.1,
                          left=0.05, right=0.95, top=0.95, bottom=0.05)
    
    # Column headers
    headers = ['Original'] + [model.upper() if model != 'cv' else 'CV-based' for model in models]
    
    # Plot header row
    for col_idx, header in enumerate(headers):
        ax = fig.add_subplot(gs[0, col_idx])
        ax.text(0.5, 0.5, header, 
                ha='center', va='center',
                fontsize=14, fontweight='bold',
                transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.axis('off')
    
    # Plot images
    for row_idx, results in enumerate(all_results):
        # Skip header row (row_idx + 1)
        actual_row = row_idx + 1
        
        # Original image
        ax = fig.add_subplot(gs[actual_row, 0])
        ax.imshow(results['original'])
        ax.set_title(os.path.splitext(results['filename'])[0], fontsize=10, pad=5)
        ax.set_xticks([])
        ax.set_yticks([])
        
        # Model predictions
        col_idx = 1
        for model in models:
            if results.get(model) is not None:
                ax = fig.add_subplot(gs[actual_row, col_idx])
                ax.imshow(results[model])
                coverage = results.get(f'{model}_coverage', 0)
                ax.set_title(f'{coverage:.1f}%', fontsize=10, pad=5)
                ax.set_xticks([])
                ax.set_yticks([])
            else:
                ax = fig.add_subplot(gs[actual_row, col_idx])
                ax.text(0.5, 0.5, 'Failed', 
                        ha='center', va='center',
                        transform=ax.transAxes,
                        fontsize=10, color='red')
                ax.set_xticks([])
                ax.set_yticks([])
                ax.axis('off')
            col_idx += 1
    
    # Add overall title
    fig.suptitle('Road Segmentation Model Comparison', 
                 fontsize=16, fontweight='bold', y=0.98)
    
    # Save figure
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    print(f"\n✅ Figure saved to: {output_path}")
    
    plt.close()
    
    return output_path

def main():
    # Specific images requested
    image_paths = [
        'sentinel2_tiles/true_rgb/tile_x0_y768.png',
        'sentinel2_tiles/true_rgb/tile_x0_y2816.png',
        'sentinel2_tiles/true_rgb/tile_x256_y1024.png',
        'sentinel2_tiles/true_rgb/tile_x256_y1280.png'
    ]
    
    # Verify images exist
    for path in image_paths:
        if not os.path.exists(path):
            print(f"❌ Error: Image not found: {path}")
            return
    
    print(f"Creating matplotlib figure table with {len(image_paths)} images...")
    
    # Create figure
    output_path = 'demo_figure_table.png'
    create_matplotlib_figure(
        image_paths=image_paths,
        models=['cv', 'segformer', 'fastseg'],
        output_path=output_path
    )
    
    print(f"\n✅ Done! Open {output_path} to view the figure table.")

if __name__ == "__main__":
    main()

