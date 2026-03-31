#!/usr/bin/env python3
"""
Automated Road Segmentation API
Deployable on AWS Lambda/EC2
"""

import os
import io
import base64
import numpy as np
from PIL import Image
import cv2
from flask import Flask, request, jsonify
from flask_cors import CORS
import json

app = Flask(__name__)
CORS(app)

class RoadSegmenter:
    """
    Automated road segmentation using computer vision techniques.
    Uses multiple feature extraction methods combined for robust detection.
    """
    
    def __init__(self):
        self.tile_size = 256
        
    def segment_roads(self, image_array):
        """
        Segment roads from satellite imagery.
        
        Steps:
        1. Preprocessing: Convert to grayscale, enhance contrast
        2. Edge detection: Canny edge detection for road boundaries
        3. Line detection: Hough transform for road lines
        4. Morphological operations: Connect road segments
        5. Region analysis: Identify road-like regions
        6. Post-processing: Clean up and refine masks
        
        Returns:
            tuple: (road_mask, confidence_map, metrics)
        """
        # Convert to grayscale
        if len(image_array.shape) == 3:
            gray = cv2.cvtColor(image_array, cv2.COLOR_RGB2GRAY)
        else:
            gray = image_array.copy()
        
        # Step 1: Contrast enhancement
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
        enhanced = clahe.apply(gray)
        
        # Step 2: Gaussian blur for noise reduction
        blurred = cv2.GaussianBlur(enhanced, (5, 5), 0)
        
        # Step 3: Edge detection (Canny)
        edges = cv2.Canny(blurred, 50, 150)
        
        # Step 4: Hough line detection for roads
        lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=50,
                                minLineLength=30, maxLineGap=10)
        
        # Step 5: Create road mask from lines
        road_mask = np.zeros_like(gray)
        if lines is not None:
            for line in lines:
                x1, y1, x2, y2 = line[0]
                cv2.line(road_mask, (x1, y1), (x2, y2), 255, 3)
        
        # Step 6: Morphological operations to connect segments
        kernel = np.ones((5, 5), np.uint8)
        road_mask = cv2.dilate(road_mask, kernel, iterations=2)
        road_mask = cv2.morphologyEx(road_mask, cv2.MORPH_CLOSE, kernel)
        
        # Step 7: Region-based analysis
        # Roads are typically darker and have specific texture
        _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Combine edge-based and region-based masks
        combined_mask = cv2.bitwise_or(
            road_mask,
            cv2.bitwise_not(binary)  # Dark regions (roads)
        )
        
        # Step 8: Filter by size and shape (roads are elongated)
        contours, _ = cv2.findContours(combined_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        final_mask = np.zeros_like(gray)
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 100:  # Filter small regions
                # Check aspect ratio (roads are elongated)
                x, y, w, h = cv2.boundingRect(contour)
                aspect_ratio = max(w, h) / max(min(w, h), 1)
                if aspect_ratio > 1.5 or area > 500:  # Elongated or large regions
                    cv2.drawContours(final_mask, [contour], -1, 255, -1)
        
        # Step 9: Final refinement
        final_mask = cv2.morphologyEx(final_mask, cv2.MORPH_CLOSE, kernel)
        final_mask = cv2.medianBlur(final_mask, 5)
        
        # Create confidence map (based on edge strength and region consistency)
        confidence_map = self._compute_confidence(gray, edges, final_mask)
        
        # Compute metrics
        metrics = self._compute_metrics(gray, final_mask, edges)
        
        return final_mask, confidence_map, metrics
    
    def _compute_confidence(self, gray, edges, mask):
        """Compute confidence map for segmentation."""
        confidence = np.zeros_like(gray, dtype=np.float32)
        
        # High confidence where edges align with mask
        edge_confidence = cv2.GaussianBlur(edges.astype(np.float32), (15, 15), 0)
        edge_confidence = edge_confidence / 255.0
        
        # High confidence where mask exists
        mask_confidence = mask.astype(np.float32) / 255.0
        
        # Combine
        confidence = 0.6 * edge_confidence + 0.4 * mask_confidence
        
        return (confidence * 255).astype(np.uint8)
    
    def _compute_metrics(self, original, mask, edges):
        """Compute unsupervised performance metrics."""
        # Road coverage percentage
        road_coverage = np.sum(mask > 0) / mask.size * 100
        
        # Edge density (roads should have edges)
        edge_density = np.sum(edges > 0) / edges.size * 100
        
        # Connectivity (roads should be connected)
        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        num_components = len(contours)
        
        # Average road width (estimated)
        if len(contours) > 0:
            widths = []
            for contour in contours[:10]:  # Sample first 10
                x, y, w, h = cv2.boundingRect(contour)
                widths.append(min(w, h))
            avg_width = np.mean(widths) if widths else 0
        else:
            avg_width = 0
        
        # Texture consistency (roads have uniform texture)
        road_regions = original[mask > 0]
        texture_std = np.std(road_regions) if len(road_regions) > 0 else 0
        
        metrics = {
            "road_coverage_percent": float(road_coverage),
            "edge_density_percent": float(edge_density),
            "num_road_components": int(num_components),
            "avg_road_width_pixels": float(avg_width),
            "texture_consistency_std": float(texture_std),
            "mask_quality_score": float(min(road_coverage / 10.0, 1.0))  # Normalized
        }
        
        return metrics

# Initialize segmenter
segmenter = RoadSegmenter()

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({"status": "healthy", "service": "road_segmentation_api"})

@app.route('/segment', methods=['POST'])
def segment():
    """
    Segment roads from uploaded image.
    
    Input:
        - image: PNG/JPG image file (via form-data or base64)
        - return_mask: boolean (default: True)
        - return_overlay: boolean (default: True)
    
    Output:
        - segmentation_mask: Base64 encoded mask image
        - overlay: Base64 encoded overlay image
        - metrics: Performance metrics
        - processing_time: Time taken in seconds
    """
    import time
    start_time = time.time()
    
    try:
        # Get image
        if 'image' in request.files:
            file = request.files['image']
            image = Image.open(io.BytesIO(file.read()))
        elif 'image_base64' in request.json:
            image_data = base64.b64decode(request.json['image_base64'])
            image = Image.open(io.BytesIO(image_data))
        else:
            return jsonify({"error": "No image provided"}), 400
        
        # Convert to RGB numpy array
        image_array = np.array(image.convert('RGB'))
        
        # Get options
        return_mask = request.form.get('return_mask', 'true').lower() == 'true'
        return_overlay = request.form.get('return_overlay', 'true').lower() == 'true'
        
        # Perform segmentation
        road_mask, confidence_map, metrics = segmenter.segment_roads(image_array)
        
        # Prepare response
        response = {
            "metrics": metrics,
            "processing_time_seconds": round(time.time() - start_time, 3)
        }
        
        # Encode mask
        if return_mask:
            mask_pil = Image.fromarray(road_mask)
            buffer = io.BytesIO()
            mask_pil.save(buffer, format='PNG')
            mask_b64 = base64.b64encode(buffer.getvalue()).decode()
            response["segmentation_mask_base64"] = mask_b64
        
        # Create overlay
        if return_overlay:
            overlay = image_array.copy()
            overlay[road_mask > 0] = [255, 0, 0]  # Red overlay
            overlay_pil = Image.fromarray(overlay)
            buffer = io.BytesIO()
            overlay_pil.save(buffer, format='PNG')
            overlay_b64 = base64.b64encode(buffer.getvalue()).decode()
            response["overlay_base64"] = overlay_b64
        
        # Add confidence map
        confidence_pil = Image.fromarray(confidence_map)
        buffer = io.BytesIO()
        confidence_pil.save(buffer, format='PNG')
        confidence_b64 = base64.b64encode(buffer.getvalue()).decode()
        response["confidence_map_base64"] = confidence_b64
        
        return jsonify(response), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/batch_segment', methods=['POST'])
def batch_segment():
    """
    Segment multiple images in batch.
    
    Input:
        - images: List of base64 encoded images
    """
    import time
    start_time = time.time()
    
    try:
        data = request.json
        images = data.get('images', [])
        
        results = []
        for i, img_b64 in enumerate(images):
            image_data = base64.b64decode(img_b64)
            image = Image.open(io.BytesIO(image_data))
            image_array = np.array(image.convert('RGB'))
            
            road_mask, confidence_map, metrics = segmenter.segment_roads(image_array)
            
            results.append({
                "image_index": i,
                "metrics": metrics
            })
        
        return jsonify({
            "results": results,
            "total_images": len(images),
            "total_time_seconds": round(time.time() - start_time, 3)
        }), 200
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)

