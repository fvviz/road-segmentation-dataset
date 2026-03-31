#!/usr/bin/env python3
"""
Generate demo prediction images from different models
Creates a comparison table showing original images + predictions from each model
"""

import os
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import argparse

sys.path.insert(0, os.path.dirname(__file__))

from pretrained_segmentation import PretrainedRoadSegmenter
from segmentation_api import RoadSegmenter

def create_overlay(original, mask, color=(255, 0, 0), alpha=0.5):
    """Create overlay visualization."""
    overlay = original.copy()
    mask_bool = mask > 0
    
    # Create colored overlay
    overlay_array = np.array(overlay)
    overlay_array[mask_bool] = (
        overlay_array[mask_bool] * (1 - alpha) + 
        np.array(color) * alpha
    ).astype(np.uint8)
    
    return Image.fromarray(overlay_array)

def add_text_label(image, text, position='top'):
    """Add text label to image."""
    img_with_text = image.copy()
    draw = ImageDraw.Draw(img_with_text)
    
    # Try to use a nice font
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 14)
    except:
        font = ImageFont.load_default()
    
    # Add background for text
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]
    
    if position == 'top':
        y = 5
    else:
        y = image.height - text_height - 5
    
    # Background rectangle
    padding = 4
    draw.rectangle(
        [(5, y - padding), (5 + text_width + padding, y + text_height + padding)],
        fill=(0, 0, 0, 180)
    )
    
    # Text
    draw.text((5, y), text, fill=(255, 255, 255), font=font)
    
    return img_with_text

def process_image(image_path, models, output_dir):
    """Process a single image with all models."""
    print(f"\nProcessing: {os.path.basename(image_path)}")
    
    # Load image
    image = Image.open(image_path)
    image_array = np.array(image.convert('RGB'))
    
    results = {
        'original': image.copy(),
        'filename': os.path.basename(image_path)
    }
    
    # CV-based method
    if 'cv' in models:
        try:
            print("  Running CV-based method...")
            cv_segmenter = RoadSegmenter()
            cv_mask, cv_confidence, cv_metrics = cv_segmenter.segment_roads(image_array)
            cv_coverage = np.sum(cv_mask > 0) / cv_mask.size * 100
            cv_overlay = create_overlay(image, cv_mask, color=(255, 0, 0))
            cv_overlay = add_text_label(cv_overlay, f"CV: {cv_coverage:.1f}%")
            results['cv'] = cv_overlay
            results['cv_coverage'] = cv_coverage
            print(f"    CV Coverage: {cv_coverage:.2f}%")
        except Exception as e:
            print(f"    CV Error: {e}")
            results['cv'] = None
    
    # SegFormer
    if 'segformer' in models:
        try:
            print("  Running SegFormer...")
            segformer = PretrainedRoadSegmenter(model_type='segformer')
            segformer_mask, _ = segformer.segment_roads(image_array)
            segformer_coverage = np.sum(segformer_mask > 0) / segformer_mask.size * 100
            segformer_overlay = create_overlay(image, segformer_mask, color=(0, 255, 0))
            segformer_overlay = add_text_label(segformer_overlay, f"SegFormer: {segformer_coverage:.1f}%")
            results['segformer'] = segformer_overlay
            results['segformer_coverage'] = segformer_coverage
            print(f"    SegFormer Coverage: {segformer_coverage:.2f}%")
        except Exception as e:
            print(f"    SegFormer Error: {e}")
            results['segformer'] = None
    
    # FastSeg
    if 'fastseg' in models:
        try:
            print("  Running FastSeg...")
            fastseg_model = PretrainedRoadSegmenter(model_type='fastseg')
            fastseg_mask, _ = fastseg_model.segment_roads(image_array)
            fastseg_coverage = np.sum(fastseg_mask > 0) / fastseg_mask.size * 100
            fastseg_overlay = create_overlay(image, fastseg_mask, color=(0, 0, 255))
            fastseg_overlay = add_text_label(fastseg_overlay, f"FastSeg: {fastseg_coverage:.1f}%")
            results['fastseg'] = fastseg_overlay
            results['fastseg_coverage'] = fastseg_coverage
            print(f"    FastSeg Coverage: {fastseg_coverage:.2f}%")
        except Exception as e:
            print(f"    FastSeg Error: {e}")
            results['fastseg'] = None
    
    return results

def create_comparison_grid(image_results_list, output_path):
    """Create a grid showing all images and their predictions."""
    num_images = len(image_results_list)
    
    if num_images == 0:
        print("No images to process!")
        return
    
    # Get model names
    model_names = ['original', 'cv', 'segformer', 'fastseg']
    available_models = []
    for model in model_names:
        if any(results.get(model) is not None for results in image_results_list):
            available_models.append(model)
    
    num_cols = len(available_models)
    num_rows = num_images
    
    # Get image size
    sample_img = image_results_list[0]['original']
    img_width, img_height = sample_img.size
    
    # Create grid
    grid_width = img_width * num_cols
    grid_height = img_height * num_rows
    
    grid = Image.new('RGB', (grid_width, grid_height), color=(255, 255, 255))
    
    # Place images
    for row_idx, results in enumerate(image_results_list):
        col_idx = 0
        
        # Original image
        if 'original' in available_models:
            original_with_label = add_text_label(
                results['original'], 
                os.path.splitext(results['filename'])[0],
                position='top'
            )
            grid.paste(original_with_label, (col_idx * img_width, row_idx * img_height))
            col_idx += 1
        
        # CV method
        if 'cv' in available_models and results.get('cv'):
            grid.paste(results['cv'], (col_idx * img_width, row_idx * img_height))
            col_idx += 1
        
        # SegFormer
        if 'segformer' in available_models and results.get('segformer'):
            grid.paste(results['segformer'], (col_idx * img_width, row_idx * img_height))
            col_idx += 1
        
        # FastSeg
        if 'fastseg' in available_models and results.get('fastseg'):
            grid.paste(results['fastseg'], (col_idx * img_width, row_idx * img_height))
            col_idx += 1
    
    # Add header row
    header_height = 40
    full_grid = Image.new('RGB', (grid_width, grid_height + header_height), color=(240, 240, 240))
    
    # Draw header
    draw = ImageDraw.Draw(full_grid)
    try:
        header_font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", 18)
    except:
        header_font = ImageFont.load_default()
    
    col_labels = {
        'original': 'Original',
        'cv': 'CV-based',
        'segformer': 'SegFormer',
        'fastseg': 'FastSeg'
    }
    
    col_idx = 0
    for model in available_models:
        label = col_labels.get(model, model)
        bbox = draw.textbbox((0, 0), label, font=header_font)
        text_width = bbox[2] - bbox[0]
        x = col_idx * img_width + (img_width - text_width) // 2
        draw.text((x, 10), label, fill=(0, 0, 0), font=header_font)
        col_idx += 1
    
    # Paste grid below header
    full_grid.paste(grid, (0, header_height))
    
    # Save
    full_grid.save(output_path)
    print(f"\n✅ Comparison grid saved to: {output_path}")
    
    return full_grid

def create_html_table(image_results_list, output_path):
    """Create an HTML table showing all comparisons."""
    html = """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Road Segmentation Model Comparison</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                margin: 20px;
                background-color: #f5f5f5;
            }
            h1 {
                color: #333;
                text-align: center;
            }
            table {
                border-collapse: collapse;
                margin: 20px auto;
                background-color: white;
                box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            }
            th {
                background-color: #4CAF50;
                color: white;
                padding: 15px;
                text-align: center;
                font-size: 16px;
            }
            td {
                padding: 10px;
                text-align: center;
                border: 1px solid #ddd;
            }
            img {
                max-width: 256px;
                height: auto;
                border: 1px solid #ccc;
            }
            .image-name {
                font-weight: bold;
                color: #666;
                margin-bottom: 10px;
            }
            .coverage {
                font-size: 12px;
                color: #888;
                margin-top: 5px;
            }
        </style>
    </head>
    <body>
        <h1>Road Segmentation Model Comparison</h1>
        <table>
            <tr>
                <th>Image</th>
                <th>Original</th>
                <th>CV-based</th>
                <th>SegFormer</th>
                <th>FastSeg</th>
            </tr>
    """
    
    # Create output directory for individual images
    img_dir = os.path.join(os.path.dirname(output_path), 'demo_images')
    os.makedirs(img_dir, exist_ok=True)
    
    for idx, results in enumerate(image_results_list):
        filename = results['filename']
        base_name = os.path.splitext(filename)[0]
        
        html += f"<tr>\n"
        html += f"    <td class='image-name'>{filename}</td>\n"
        
        # Original
        orig_path = f"demo_images/{base_name}_original.png"
        results['original'].save(os.path.join(os.path.dirname(output_path), orig_path))
        html += f"    <td><img src='{orig_path}' alt='Original'><br><div class='coverage'>Original Image</div></td>\n"
        
        # CV
        if results.get('cv'):
            cv_path = f"demo_images/{base_name}_cv.png"
            results['cv'].save(os.path.join(os.path.dirname(output_path), cv_path))
            coverage = results.get('cv_coverage', 0)
            html += f"    <td><img src='{cv_path}' alt='CV'><br><div class='coverage'>{coverage:.1f}% roads</div></td>\n"
        else:
            html += f"    <td>-</td>\n"
        
        # SegFormer
        if results.get('segformer'):
            seg_path = f"demo_images/{base_name}_segformer.png"
            results['segformer'].save(os.path.join(os.path.dirname(output_path), seg_path))
            coverage = results.get('segformer_coverage', 0)
            html += f"    <td><img src='{seg_path}' alt='SegFormer'><br><div class='coverage'>{coverage:.1f}% roads</div></td>\n"
        else:
            html += f"    <td>-</td>\n"
        
        # FastSeg
        if results.get('fastseg'):
            fast_path = f"demo_images/{base_name}_fastseg.png"
            results['fastseg'].save(os.path.join(os.path.dirname(output_path), fast_path))
            coverage = results.get('fastseg_coverage', 0)
            html += f"    <td><img src='{fast_path}' alt='FastSeg'><br><div class='coverage'>{coverage:.1f}% roads</div></td>\n"
        else:
            html += f"    <td>-</td>\n"
        
        html += f"</tr>\n"
    
    html += """
        </table>
    </body>
    </html>
    """
    
    with open(output_path, 'w') as f:
        f.write(html)
    
    print(f"✅ HTML table saved to: {output_path}")

def main():
    parser = argparse.ArgumentParser(description='Generate demo prediction images')
    parser.add_argument('--images', type=str, nargs='+',
                       help='List of image paths (or directory)')
    parser.add_argument('--directory', type=str,
                       default='sentinel2_tiles/true_rgb',
                       help='Directory containing images')
    parser.add_argument('--num-images', type=int, default=6,
                       help='Number of images to process')
    parser.add_argument('--models', type=str, nargs='+',
                       default=['cv', 'segformer', 'fastseg'],
                       choices=['cv', 'segformer', 'fastseg'],
                       help='Models to use')
    parser.add_argument('--output-dir', type=str, default='demo_results',
                       help='Output directory')
    
    args = parser.parse_args()
    
    # Get image list
    if args.images:
        image_paths = args.images
    else:
        import glob
        all_images = sorted(glob.glob(os.path.join(args.directory, '*.png')))
        # Select diverse images (every nth image)
        step = max(1, len(all_images) // args.num_images)
        image_paths = all_images[::step][:args.num_images]
    
    print(f"Processing {len(image_paths)} images with models: {args.models}")
    
    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)
    
    # Process all images
    all_results = []
    for image_path in image_paths:
        if not os.path.exists(image_path):
            print(f"⚠️  Image not found: {image_path}")
            continue
        
        try:
            results = process_image(image_path, args.models, args.output_dir)
            all_results.append(results)
        except Exception as e:
            print(f"❌ Error processing {image_path}: {e}")
            import traceback
            traceback.print_exc()
    
    if not all_results:
        print("No images processed successfully!")
        return
    
    # Create comparison grid
    grid_path = os.path.join(args.output_dir, 'comparison_grid.png')
    create_comparison_grid(all_results, grid_path)
    
    # Create HTML table
    html_path = os.path.join(args.output_dir, 'comparison_table.html')
    create_html_table(all_results, html_path)
    
    print(f"\n{'='*70}")
    print("✅ Demo generation complete!")
    print(f"   Grid image: {grid_path}")
    print(f"   HTML table: {html_path}")
    print(f"   Individual images: {os.path.join(args.output_dir, 'demo_images')}")
    print('='*70)

if __name__ == "__main__":
    main()


