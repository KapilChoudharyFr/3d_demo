import os
import sys
import time
import json
import base64
import glob
import atexit
from flask import Flask, Response, jsonify, send_from_directory, request

# Import the pipeline from final_/pipeline.py
from final_.pipeline import process_and_infer

# Import the camera capture module
from camera_capture import CameraCapture

app = Flask(__name__)

# ── Camera singleton ─────────────────────────────────────────────────
camera_instance = CameraCapture()

def _shutdown_camera():
    """Gracefully shut down the camera when the app exits."""
    try:
        camera_instance.shutdown()
    except Exception:
        pass

atexit.register(_shutdown_camera)

@app.route('/')
def index():
    return send_from_directory('Frontend', 'index.html')

@app.route('/api/list_plys', methods=['GET'])
def list_plys():
    """Scans the workspace for .ply files to populate the frontend dropdown."""
    workspace_dir = os.getcwd()
    ply_files = []
    
    # We will search the root and DATA directories (max depth 3 for simplicity)
    search_paths = [
        os.path.join(workspace_dir, '*.ply'),
        os.path.join(workspace_dir, 'DATA', '**', '*.ply')
    ]
    
    for path in search_paths:
        for filepath in glob.glob(path, recursive=True):
            # Return paths relative to workspace
            rel_path = os.path.relpath(filepath, workspace_dir)
            ply_files.append(rel_path)
            
    # Remove duplicates and sort
    ply_files = sorted(list(set(ply_files)))
    return jsonify({"success": True, "files": ply_files})

@app.route('/api/browse', methods=['GET'])
def browse():
    """Browse the filesystem for directories and .ply files."""
    path = request.args.get('path', os.path.expanduser('~'))
    
    # Normalize and resolve the path
    path = os.path.realpath(path)
    
    if not os.path.exists(path):
        path = os.path.expanduser('~')
    
    if not os.path.isdir(path):
        path = os.path.dirname(path)

    try:
        entries = []
        # Add parent directory entry
        parent = os.path.dirname(path)
        if parent != path:
            entries.append({'name': '..', 'path': parent, 'type': 'dir'})
        
        for entry in sorted(os.scandir(path), key=lambda e: (not e.is_dir(), e.name.lower())):
            if entry.name.startswith('.'):
                continue  # skip hidden
            if entry.is_dir():
                entries.append({'name': entry.name, 'path': entry.path, 'type': 'dir'})
            elif entry.name.lower().endswith('.ply'):
                entries.append({'name': entry.name, 'path': entry.path, 'type': 'ply'})
        
        return jsonify({'success': True, 'current': path, 'entries': entries})
    except PermissionError:
        return jsonify({'success': False, 'error': 'Permission denied', 'current': path, 'entries': []})

@app.route('/api/process_ply', methods=['POST'])
def process_ply():
    """Processes a selected PLY file and returns the result."""
    data = request.json
    if not data or 'ply_path' not in data:
        return jsonify({"success": False, "error": "ply_path is required"}), 400
        
    ply_path = data['ply_path']
    
    # Support both absolute paths and paths relative to workspace
    if os.path.isabs(ply_path):
        abs_ply_path = ply_path
    else:
        abs_ply_path = os.path.join(os.getcwd(), ply_path)
    
    if not os.path.exists(abs_ply_path):
        return jsonify({"success": False, "error": "File not found"}), 404
        
    model_path = "/home/frinks/ALL_DEMO/3d_demo/3d_demo/final_/best.pt"
    
    try:
        print(f"Processing PLY: {abs_ply_path}")
        annotated_path, predicted_text, character_heights = process_and_infer(
            img_path=abs_ply_path,
            model_path=model_path,
            pad=20,
            conf=0.7,
            csv_path="character_depths.csv"
        )
        
        # Read the annotated image and encode to base64
        with open(annotated_path, "rb") as img_file:
            img_b64 = base64.b64encode(img_file.read()).decode('utf-8')
            
        # If depth count doesn't match character count, remove the first depth
        if len(character_heights) != len(predicted_text):
            print(f"[INFO] Depth count ({len(character_heights)}) != char count ({len(predicted_text)}), removing first depth entry.")
            if len(character_heights) > 0:
                character_heights = character_heights[1:]

        characters = []
        max_len = max(len(predicted_text), len(character_heights))
        for i in range(max_len):
            char = predicted_text[i] if i < len(predicted_text) else "-"
            depth = float(character_heights[i]) if i < len(character_heights) else 10.0
            characters.append({"char": char, "depth": depth})
        
        
        return jsonify({
            "success": True,
            "image_base64": img_b64,
            "characters": characters,
            "predicted_text": predicted_text
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


# ── Camera API Endpoints ─────────────────────────────────────────────

@app.route('/api/camera/status', methods=['GET'])
def camera_status():
    """Check whether the camera is initialised and ready."""
    return jsonify({
        "success": True,
        "initialized": camera_instance.is_ready,
        "scan_count": camera_instance.scan_count,
    })


@app.route('/api/camera/init', methods=['POST'])
def camera_init():
    """Initialise the 3D camera (discover → open → start measuring)."""
    try:
        camera_instance.initialize()
        return jsonify({"success": True, "message": "Camera initialised successfully."})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/camera/capture', methods=['POST'])
def camera_capture():
    """Capture a single depth frame, convert to point cloud, save as .ply.
    Returns the path to the saved file so the frontend can auto-select it.
    """
    if not camera_instance.is_ready:
        return jsonify({
            "success": False,
            "error": "Camera not initialised. Click 'Init Camera' first."
        }), 400

    try:
        filepath = camera_instance.capture()

        # ── Auto-process the captured PLY through the pipeline ──
        model_path = "/home/frinks/ALL_DEMO/3d_demo/3d_demo/final_/best.pt"
        print(f"[CameraCapture] Auto-processing: {filepath}")

        annotated_path, predicted_text, character_heights = process_and_infer(
            img_path=filepath,
            model_path=model_path,
            pad=20,
            conf=0.7,
            csv_path="character_depths.csv"
        )

        # Read the annotated image and encode to base64
        with open(annotated_path, "rb") as img_file:
            img_b64 = base64.b64encode(img_file.read()).decode('utf-8')

        # If depth count doesn't match character count, remove the first depth
        if len(character_heights) != len(predicted_text):
            print(f"[INFO] Depth count ({len(character_heights)}) != char count ({len(predicted_text)}), removing first depth entry.")
            if len(character_heights) > 0:
                character_heights = character_heights[1:]

        characters = []
        max_len = max(len(predicted_text), len(character_heights))
        for i in range(max_len):
            char = predicted_text[i] if i < len(predicted_text) else "-"
            depth = float(character_heights[i]) if i < len(character_heights) else 10.0
            characters.append({"char": char, "depth": depth})

        return jsonify({
            "success": True,
            "ply_path": filepath,
            "scan_count": camera_instance.scan_count,
            "message": f"Captured & processed scan #{camera_instance.scan_count}",
            "image_base64": img_b64,
            "characters": characters,
            "predicted_text": predicted_text
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


@app.route('/api/camera/capture_only', methods=['POST'])
def camera_capture_only():
    """Capture a single depth frame and save as .ply WITHOUT processing.
    Use this to inspect the raw captured PLY file.
    """
    if not camera_instance.is_ready:
        return jsonify({
            "success": False,
            "error": "Camera not initialised. Click 'Init Camera' first."
        }), 400

    try:
        filepath = camera_instance.capture()
        print(f"[CameraCapture] Raw capture saved (no processing): {filepath}")
        return jsonify({
            "success": True,
            "ply_path": filepath,
            "scan_count": camera_instance.scan_count,
            "message": f"Raw scan #{camera_instance.scan_count} saved to: {filepath}"
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500


if __name__ == '__main__':
    # Add a fallback banner
    print("=" * 60)
    print("🚀 Wheel Defect Detection Mock Server Running!")
    print("👉 Open http://localhost:5005 in your browser to view the application.")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5005, debug=True)
