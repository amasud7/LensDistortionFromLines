"""
Batch lens distortion correction for Kaggle competition.

Usage:
    python batch_undistort.py --input_dir /path/to/test/images --output_dir /path/to/output

This script:
1. Reads all images from input_dir
2. Runs automatic lens distortion correction on each
3. Saves corrected images to output_dir (as PNG)
4. Creates a zip file ready for upload to the scoring service
"""

import sys
import os
import json
import zipfile
import traceback
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed

import cv2
import numpy as np

# Add the python directory to sys.path so we can import the pybind module
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from lens_distortion_module import process_image_bgr_numpy


SUPPORTED_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.tif', '.tiff', '.bmp'}


def correct_single_image(
    input_path: str,
    output_path: str,
    canny_high_threshold: float = 0.8,
    initial_distortion_parameter: float = 0.0,
    final_distortion_parameter: float = 3.0,
    distance_point_line_max_hough: float = 3.0,
    angle_point_orientation_max_difference: float = 10.0,
    max_lines: int = 100,
) -> dict:
    """
    Correct lens distortion for a single image.

    Returns a dict with keys: success, input_path, output_path, and distortion params.
    """
    img = cv2.imread(input_path, cv2.IMREAD_COLOR)
    if img is None:
        return {'success': False, 'input_path': input_path, 'error': 'Could not read image'}

    h, w = img.shape[:2]

    try:
        undistorted, res = process_image_bgr_numpy(
            img,
            write_intermediates=False,
            write_output=False,
            canny_high_threshold=canny_high_threshold,
            initial_distortion_parameter=initial_distortion_parameter,
            final_distortion_parameter=final_distortion_parameter,
            distance_point_line_max_hough=distance_point_line_max_hough,
            angle_point_orientation_max_difference=angle_point_orientation_max_difference,
            max_lines=max_lines,
        )
    except Exception as e:
        return {
            'success': False,
            'input_path': input_path,
            'error': f'Algorithm failed: {traceback.format_exc()}',
        }

    if not res.get('success', False):
        # Algorithm couldn't find distortion — save the original image as-is
        undistorted = img

    # Convert from BGR (OpenCV) to RGB then back — the module returns RGB
    # Actually process_image_bgr_numpy returns RGB, and cv2.imwrite expects BGR
    output_bgr = cv2.cvtColor(undistorted, cv2.COLOR_RGB2BGR)
    cv2.imwrite(output_path, output_bgr)

    return {
        'success': res.get('success', False),
        'input_path': input_path,
        'output_path': output_path,
        'd1': res.get('d1', 0.0),
        'd2': res.get('d2', 0.0),
        'cx': res.get('cx', 0.0),
        'cy': res.get('cy', 0.0),
        'width': w,
        'height': h,
    }


def batch_correct(
    input_dir: str,
    output_dir: str,
    output_format: str = '.png',
    canny_high_threshold: float = 0.8,
    initial_distortion_parameter: float = 0.0,
    final_distortion_parameter: float = 3.0,
    distance_point_line_max_hough: float = 3.0,
    angle_point_orientation_max_difference: float = 10.0,
    max_lines: int = 100,
):
    """
    Process all images in input_dir and save corrected versions to output_dir.
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Collect all image files
    image_files = sorted([
        f for f in input_path.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ])

    if not image_files:
        print(f"No images found in {input_dir}")
        return []

    print(f"Found {len(image_files)} images to process")

    results = []
    for i, img_file in enumerate(image_files, 1):
        # Output filename: same stem, but always .png for lossless output
        out_name = img_file.stem + output_format
        out_file = str(output_path / out_name)

        print(f"[{i}/{len(image_files)}] Processing {img_file.name} ... ", end='', flush=True)

        result = correct_single_image(
            str(img_file),
            out_file,
            canny_high_threshold=canny_high_threshold,
            initial_distortion_parameter=initial_distortion_parameter,
            final_distortion_parameter=final_distortion_parameter,
            distance_point_line_max_hough=distance_point_line_max_hough,
            angle_point_orientation_max_difference=angle_point_orientation_max_difference,
            max_lines=max_lines,
        )

        if result['success']:
            print(f"OK  (d1={result['d1']:.6f}, d2={result['d2']:.6f})")
        else:
            error = result.get('error', 'No distortion detected — saved original')
            print(f"FALLBACK  ({error})")

        results.append(result)

    # Summary
    n_success = sum(1 for r in results if r['success'])
    print(f"\nDone: {n_success}/{len(results)} images corrected, "
          f"{len(results) - n_success} used original (no distortion detected)")

    return results


def create_submission_zip(output_dir: str, zip_path: str = None):
    """
    Create a zip file of all corrected images for upload to the scoring service.
    """
    output_path = Path(output_dir)
    if zip_path is None:
        zip_path = str(output_path.parent / 'submission.zip')

    image_files = sorted([
        f for f in output_path.iterdir()
        if f.is_file() and f.suffix.lower() in SUPPORTED_EXTENSIONS
    ])

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_STORED) as zf:
        for img_file in image_files:
            zf.write(str(img_file), img_file.name)

    size_mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"Created {zip_path} ({size_mb:.1f} MB, {len(image_files)} images)")
    return zip_path


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Batch lens distortion correction')
    parser.add_argument('--input_dir', type=str,
                        default='/tmp/kaggle_lens_distortion/test/',
                        help='Directory containing distorted test images')
    parser.add_argument('--output_dir', type=str,
                        default='/tmp/kaggle_lens_distortion/corrected/',
                        help='Directory to save corrected images')
    parser.add_argument('--output_format', type=str, default='.png',
                        help='Output image format (default: .png)')
    parser.add_argument('--canny', type=float, default=0.8,
                        help='Canny high threshold (0.7-1.0)')
    parser.add_argument('--dist_min', type=float, default=0.0,
                        help='Initial distortion parameter (>= -0.5)')
    parser.add_argument('--dist_max', type=float, default=3.0,
                        help='Final distortion parameter')
    parser.add_argument('--hough_dist', type=float, default=3.0,
                        help='Max distance point-line for Hough')
    parser.add_argument('--hough_angle', type=float, default=10.0,
                        help='Max angle difference for Hough (degrees)')
    parser.add_argument('--max_lines', type=int, default=100,
                        help='Maximum number of lines to detect')
    parser.add_argument('--no_zip', action='store_true',
                        help='Skip creating submission zip')
    args = parser.parse_args()

    results = batch_correct(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        output_format=args.output_format,
        canny_high_threshold=args.canny,
        initial_distortion_parameter=args.dist_min,
        final_distortion_parameter=args.dist_max,
        distance_point_line_max_hough=args.hough_dist,
        angle_point_orientation_max_difference=args.hough_angle,
        max_lines=args.max_lines,
    )

    # Save results metadata
    results_path = Path(args.output_dir) / 'results.json'
    with open(results_path, 'w') as f:
        json.dump(results, f, indent=2)
    print(f"Results metadata saved to {results_path}")

    # Create submission zip
    if not args.no_zip:
        create_submission_zip(args.output_dir)
