import os
import csv
import json
import numpy as np
import cv2
from PIL import Image
from ultralytics import YOLO
import open3d as o3d
import sys

# Add the directory of this file to sys.path to ensure preprocessing_no_vis is importable
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import pipeline_new_old as pnv
import preprocessing as pnv1


# Global model cache to avoid reloading weights repeatedly
_MODEL_CACHE = {}

WORKSPACE_DIR = os.getcwd()

def preprocess_ply(ply_path, output_dir=None):
    """
    Preprocesses a 3D PLY file using the headless pipeline in preprocessing_no_vis.py.
    Extracts characters, and saves a 2D projection image.
    Returns:
      The path to the saved 2D projection PNG image.
    """
    if not os.path.exists(ply_path):
        raise FileNotFoundError(f"Source PLY file not found: {ply_path}")

    if output_dir is None:
        output_dir = os.path.join(WORKSPACE_DIR, "images_processed")
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"\n[3D Preprocess] Processing point cloud: {ply_path}")
    pcd = pnv.preprocess_point_cloud(ply_path)
    filtered_pcd = pnv.filter_from_top_z(pcd, top_height=10)
    filtered_pcd = pnv.filter_points_in_width_range(filtered_pcd, width_range=[-15, 20])
    labels = pnv.dbscan_clustering(filtered_pcd, eps=.2, min_points=10)
    
    if len(labels) == 0 or labels.max() < 0:
        raise ValueError(f"No clusters found in {ply_path}")
        
    cluster_list, plane_model_list, plane_inlier_pcd_list = pnv.get_each_cluster_points(
        filtered_pcd, labels, distances_min=.2, distances_max=1
    )
    plane_inlier_pcd_list = pnv.remove_statistical_outlier_points(
        plane_inlier_pcd_list, nb_neighbors=40, std_ratio=2
    )
    # plane_inlier_pcd_list = pnv.remove_radius_outlier_points(plane_inlier_pcd_list,radius=0.1,nb_points=20)
    character_heights = pnv.get_bbox_character_heights(plane_model_list, plane_inlier_pcd_list)
    # invert the character_heights list 
    character_heights = character_heights[::-1]
    print("character_heights",character_heights)
    
    
    base_name = os.path.splitext(os.path.basename(ply_path))[0]
    
    # Save processed point clouds (combine and write to .ply)
    output_ply_path = os.path.join(output_dir, f"{base_name}_processed.ply")
    if len(plane_inlier_pcd_list) > 0:
        combined_pcd = o3d.geometry.PointCloud()
        for char_pcd in plane_inlier_pcd_list:
            combined_pcd += char_pcd
        o3d.io.write_point_cloud(output_ply_path, combined_pcd)
        print(f"  [3D Preprocess] Saved processed point cloud: {output_ply_path}")
    else:
        print("  [3D Preprocess] WARNING: No character points were successfully isolated.")
        
    # Save the 2D projection PNG using the headless matplotlib function
    output_png_path = os.path.join(output_dir, f"{base_name}_projection.png")
    pnv1.save_pcd_visualization_screen_headless(plane_inlier_pcd_list, output_png_path)
    
    return output_png_path, character_heights

def preprocess_image(img_path, output_dir=None, pad=20, threshold=30):
    """
    Step 1: Preprocess the input image.
      - Automatically detects background color (light vs dark)
      - Converts dark background + colored characters -> White background + black characters
      - Keeps light background + dark characters -> White background + black characters
      - Finds bounding box of character pixels
      - Adds padding (default 20px)
      - Crops and saves the processed image
    Returns:
      The absolute path to the saved preprocessed image.
    """
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Source image not found: {img_path}")
        
    if output_dir is None:
        output_dir = os.path.join(WORKSPACE_DIR, "images_processed")
    os.makedirs(output_dir, exist_ok=True)
    
    name = os.path.splitext(os.path.basename(img_path))[0]
    img = Image.open(img_path).convert("RGB")
    
    # Auto-rotate vertical images (height > width) to be horizontal
    width, height = img.size
    if height > width:
        # ROTATE_270 rotates 90 degrees clockwise
        # This maps top-to-bottom reading order to left-to-right reading order (clockwise)
        img = img.transpose(Image.ROTATE_270)
        print(f"  [Auto-rotate] Rotated vertical image {os.path.basename(img_path)} (height={height}, width={width}) to horizontal.")

    arr = np.array(img)

    # Estimate background: light or dark?
    h, w = arr.shape[:2]
    corners = [
        arr[0, 0],
        arr[0, w-1],
        arr[h-1, 0],
        arr[h-1, w-1]
    ]
    avg_corner = np.mean(corners, axis=(0, 1))
    is_light_bg = avg_corner > 127

    if is_light_bg:
        # Background is already light. Characters are dark.
        mask = np.any(arr < 255 - threshold, axis=2)
    else:
        # Background is dark. Characters are light/colored.
        mask = np.any(arr > threshold, axis=2)

    if not mask.any():
        # Fallback: if no characters are found, save and return original image
        out_name = f"{name}_processed.png"
        out_path = os.path.join(output_dir, out_name)
        img.save(out_path)
        return out_path

    # White background + BLACK characters
    result = np.ones_like(arr) * 255
    result[mask] = [0, 0, 0]

    # Find bounding box
    rows = np.where(mask.any(axis=1))[0]
    cols = np.where(mask.any(axis=0))[0]
    r_min, r_max = rows[0], rows[-1]
    c_min, c_max = cols[0], cols[-1]

    # Apply padding, clamped to image boundaries
    H, W = arr.shape[:2]
    r_min_p = max(0, r_min - pad)
    r_max_p = min(H - 1, r_max + pad)
    c_min_p = max(0, c_min - pad)
    c_max_p = min(W - 1, c_max + pad)

    # Crop and save
    crop = result[r_min_p:r_max_p + 1, c_min_p:c_max_p + 1]
    out_img = Image.fromarray(crop.astype(np.uint8))

    out_name = f"{name}_processed.png"
    out_path = os.path.join(output_dir, out_name)
    out_img.save(out_path)
    
    return out_path

def predict_image(img_path, model_path=None, output_dir=None, conf=0.7):
    """
    Step 2: Run YOLO inference on the preprocessed image.
      - Loads the YOLO model
      - Runs inference
      - Sorts bounding boxes from left to right to reconstruct the character string
      - Saves the annotated detection image
    Returns:
      (saved_annotated_image_path, predicted_string)
    """
    if not os.path.exists(img_path):
        raise FileNotFoundError(f"Processed image not found for inference: {img_path}")
        
    if model_path is None:
        raise ValueError("Model path must be specified.")
        
    if output_dir is None:
        output_dir = os.path.join(WORKSPACE_DIR, "images_results")
    os.makedirs(output_dir, exist_ok=True)
    
    # Load model from cache or path
    if model_path not in _MODEL_CACHE:
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"YOLO model weights not found at: {model_path}")
        _MODEL_CACHE[model_path] = YOLO(model_path)
    model = _MODEL_CACHE[model_path]
    
    # Run inference
    results = model(img_path, verbose=False, conf=conf)
    result = results[0]
    
    # Extract bounding boxes
    detections = []
    for box in result.boxes:
        xyxy = box.xyxy[0].tolist()
        x_min = xyxy[0]
        conf_val = float(box.conf[0])
        cls_id = int(box.cls[0])
        char = model.names[cls_id]
        detections.append((x_min, char, conf_val))
        
    # Sort detections from left to right (x-coordinate) to reconstruct the text
    detections.sort(key=lambda x: x[0])
    pred_str = "".join([char for _, char, _ in detections])
    
    # Save the annotated prediction image
    annotated_img = result.plot(conf=False)
    filename = os.path.basename(img_path)
    out_img_path = os.path.join(output_dir, f"pred_{filename}")
    cv2.imwrite(out_img_path, annotated_img)
    
    return out_img_path, pred_str

def update_character_depths_csv(csv_path, file_path, predicted_text, character_heights):
    """
    Updates a CSV file with character depths for a processed file.
    
    csv_path: path to the CSV file to write/update.
    file_path: path to the processed file (stored in the 'file_path' column).
    predicted_text: list/string of predicted characters.
    character_heights: list of depths corresponding to detected clusters.
    """
    if not csv_path:
        return
        
    # Standardize paths to be relative to the workspace if they are inside
    workspace_dir = os.getcwd()
    rel_file_path = os.path.relpath(os.path.abspath(file_path), workspace_dir)
    # If the relative path starts with '..', it is outside workspace. Keep absolute path.
    if rel_file_path.startswith('..'):
        rel_file_path = os.path.abspath(file_path)

    # Perform alignment logic similar to app.py
    aligned_heights = list(character_heights)
    if len(aligned_heights) != len(predicted_text):
        if len(aligned_heights) > 0:
            aligned_heights = aligned_heights[1:]

    # Map characters to their depths
    char_depths = {}
    max_len = max(len(predicted_text), len(aligned_heights))
    for i in range(max_len):
        char = predicted_text[i] if i < len(predicted_text) else "-"
        depth = float(aligned_heights[i]) if i < len(aligned_heights) else 10.0
        if not char or char == "-":
            continue
        char = str(char)
        if char not in char_depths:
            char_depths[char] = []
        char_depths[char].append(str(depth))

    # 1. Read existing data if the file exists
    rows = []
    headers = ['file_path']
    
    if os.path.exists(csv_path):
        try:
            with open(csv_path, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                if reader.fieldnames:
                    headers = list(reader.fieldnames)
                    if 'file_path' not in headers:
                        headers.insert(0, 'file_path')
                for row in reader:
                    rows.append(row)
        except Exception as e:
            print(f"[CSV Error] Failed to read existing CSV {csv_path}: {e}")

    # Create new row representation
    new_row_data = {'file_path': rel_file_path}
    for char, depths in char_depths.items():
        new_row_data[char] = ", ".join(depths)
        if char not in headers:
            headers.append(char)

    # 3. Update existing row or append new row
    found = False
    for i, row in enumerate(rows):
        if os.path.normpath(row.get('file_path', '')) == os.path.normpath(rel_file_path):
            updated_row = {'file_path': rel_file_path}
            # Initialize all character columns to empty first to clear any stale data
            for h in headers:
                if h != 'file_path':
                    updated_row[h] = ""
            updated_row.update(new_row_data)
            rows[i] = updated_row
            found = True
            break
            
    if not found:
        rows.append(new_row_data)
        
    # Ensure all rows have all keys present in headers to avoid KeyError
    for row in rows:
        for h in headers:
            if h not in row:
                row[h] = ""
                
    try:
        # Create directories if they don't exist
        os.makedirs(os.path.dirname(os.path.abspath(csv_path)), exist_ok=True)
        with open(csv_path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            rows.sort(key=lambda r: r.get('file_path', ''))
            writer.writerows(rows)
        print(f"[CSV Success] Saved/updated character depths in {csv_path}")
    except Exception as e:
        print(f"[CSV Error] Failed to write CSV {csv_path}: {e}")

def process_and_infer(img_path, model_path=None, processed_dir=None, results_dir=None, pad=20, conf=0.7, csv_path=None):
    """
    Unified Pipeline:
      1. Preprocesses 3D PLY (if applicable) -> 2D projection
      2. Preprocesses 2D image (saves to processed_dir)
      3. Runs YOLO inference on preprocessed image (saves annotated image to results_dir)
    Returns:
      (saved_annotated_image_path, predicted_string, character_heights)
    """
    orig_path = img_path
    character_heights = []
    if img_path.lower().endswith('.ply'):
        img_path, character_heights = preprocess_ply(img_path, output_dir=processed_dir)

    # 1. Preprocess
    processed_path = preprocess_image(img_path, output_dir=processed_dir, pad=pad)
    
    # 2. Inference
    annotated_path, predicted_text = predict_image(
        img_path=processed_path,
        model_path=model_path,
        output_dir=results_dir,
        conf=conf
    )
    
    # 3. CSV Logging
    if csv_path:
        update_character_depths_csv(csv_path, orig_path, predicted_text, character_heights)
    
    return annotated_path, predicted_text, character_heights

def run_pipeline(img_path, model_path, processed_dir=None, results_dir=None, pad=20, conf=0.7):
    """
    Step 1: Preprocesses 3D PLY (if applicable) -> 2D projection.
    Step 2: Preprocesses the raw input image (handles both light/dark backgrounds).
    Step 3: Performs YOLO inference.
    Returns:
      The absolute path to the annotated prediction visualization image.
    """
    if img_path.lower().endswith('.ply'):
        img_path, _ = preprocess_ply(img_path, output_dir=processed_dir)

    # 1. Preprocess the raw image
    processed_path = preprocess_image(img_path, output_dir=processed_dir, pad=pad)
    
    # 2. Run YOLO inference
    annotated_path, _ = predict_image(
        img_path=processed_path,
        model_path=model_path,
        output_dir=results_dir,
        conf=conf
    )
    
    return annotated_path

if __name__ == "__main__":
    import argparse
    import glob
    
    parser = argparse.ArgumentParser(description="Standalone Character Preprocessing & YOLO Inference Pipeline")
    parser.add_argument("--image", type=str, required=True, help="Path to raw input image, PLY file, or a directory of files")
    parser.add_argument("--model", type=str, required=True, help="Path to the trained YOLO weights (.pt file)")
    parser.add_argument("--processed_dir", type=str, default=None, help="Directory to save preprocessed images")
    parser.add_argument("--results_dir", type=str, default=None, help="Directory to save final prediction images")
    parser.add_argument("--pad", type=int, default=20, help="Padding around character crops (default: 20)")
    parser.add_argument("--conf", type=float, default=0.7, help="YOLO confidence threshold (default: 0.7)")
    parser.add_argument("--csv", type=str, default=None, help="Path to output CSV file to log character depths")
    
    args = parser.parse_args()
    
    if os.path.isdir(args.image):
        # Batch mode
        img_extensions = (".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".tif", ".ply")
        img_paths = sorted([
            p for p in glob.glob(os.path.join(args.image, "*"))
            if p.lower().endswith(img_extensions)
        ])
        
        if not img_paths:
            print(f"No valid files found in directory: {args.image}")
            exit(0)
            
        print(f"\nRunning pipeline on {len(img_paths)} files from directory: {args.image}")
        print("=" * 80)
        
        for img_path in img_paths:
            try:
                ann_path, pred_str, char_heights = process_and_infer(
                    img_path=img_path,
                    model_path=args.model,
                    processed_dir=args.processed_dir,
                    results_dir=args.results_dir,
                    pad=args.pad,
                    conf=args.conf,
                    csv_path=args.csv
                )
                print(f"File: {os.path.basename(img_path)}")
                print(f"  Predicted Text: '{pred_str}'")
                print(f"  Annotated: {ann_path}")
                print("-" * 80)
            except Exception as e:
                print(f"Error executing pipeline for {os.path.basename(img_path)}: {e}")
                
    else:
        # Single file mode
        try:
            ann_path, pred_str, char_heights = process_and_infer(
                img_path=args.image,
                model_path=args.model,
                processed_dir=args.processed_dir,
                results_dir=args.results_dir,
                pad=args.pad,
                conf=args.conf,
                csv_path=args.csv
            )
            print("\nPipeline executed successfully!")
            print(f"Predicted Text: '{pred_str}'")
            print(f"Annotated Output Path: {ann_path}")
        except Exception as e:
            print(f"Error executing pipeline: {e}")
