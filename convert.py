#!/usr/bin/env python3
"""
Complete Map Conversion Pipeline
Image → SVG (2D) → STL (3D)
"""

import sys
import subprocess
from pathlib import Path


def run_step(script_name, description):
    """Run a conversion step"""
    print(f"\n{'='*60}")
    print(f"STEP: {description}")
    print('='*60)

    try:
        result = subprocess.run(
            [sys.executable, script_name],
            check=True,
            capture_output=False
        )
        print(f"✓ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} failed: {e}")
        return False
    except Exception as e:
        print(f"✗ Error running {script_name}: {e}")
        return False


def main():
    """Run the complete pipeline"""
    print("\n" + "="*60)
    print("MAP CONVERSION PIPELINE")
    print("Image → SVG (2D) → STL (3D)")
    print("="*60)

    # Check if scripts exist
    scripts = {
        'image_to_svg.py': 'Convert images to SVG (2D)',
        'svg_to_stl.py': 'Convert SVG to STL (3D)'
    }

    for script, desc in scripts.items():
        if not Path(script).exists():
            print(f"✗ Error: {script} not found!")
            return 1

    # Check if input directory has files
    input_path = Path('input')
    if not input_path.exists():
        print("✗ Error: input/ directory not found!")
        return 1

    # Check for all supported image formats
    image_extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.gif', '*.tiff', '*.tif', '*.webp']
    image_files = []
    for ext in image_extensions:
        image_files.extend(input_path.glob(ext))

    if not image_files:
        print("✗ Error: No image files found in input/ directory!")
        print("Supported formats: JPEG, PNG, BMP, GIF, TIFF, WebP")
        return 1

    print(f"\nFound {len(image_files)} image(s) to process:")
    for img in image_files:
        print(f"  - {img.name}")

    # Step 1: Image to SVG
    if not run_step('image_to_svg.py', 'Image → SVG (2D)'):
        print("\n✗ Pipeline failed at step 1")
        return 1

    # Step 2: SVG to STL
    if not run_step('svg_to_stl.py', 'SVG → STL (3D)'):
        print("\n✗ Pipeline failed at step 2")
        return 1

    # Success
    print("\n" + "="*60)
    print("PIPELINE COMPLETE!")
    print("="*60)
    print("\nOutput files:")
    print(f"  2D SVG files: output2D/")
    print(f"  3D STL files: output3D/")
    print("\nYou can now open the STL files in any 3D viewer software")
    print("such as MeshLab, Blender, or online viewers.")
    print("="*60 + "\n")

    return 0


if __name__ == '__main__':
    sys.exit(main())
