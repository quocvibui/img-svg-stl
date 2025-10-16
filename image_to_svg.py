#!/usr/bin/env python3
"""
[HELPER SCRIPT - Stage 1] Image to SVG Converter

This script is called automatically by convert.py
You can also run it standalone: python image_to_svg.py

Converts raster images from input/ folder to SVG format in output2D/ folder
"""

import os
import sys
from pathlib import Path
import vtracer
import subprocess

def convert_image_to_svg(input_path, output_path, **kwargs):
    """
    Convert a raster image to SVG using vtracer

    Args:
        input_path: Path to input image file
        output_path: Path to output SVG file
        **kwargs: Additional parameters for vtracer
    """
    # Default parameters optimized for map images
    default_params = {
        'colormode': 'color',  # 'color' or 'binary'
        'hierarchical': 'stacked',  # 'stacked' or 'cutout'
        'mode': 'polygon',  # 'spline', 'polygon', or 'none'
        'filter_speckle': 4,  # Remove small artifacts (good for maps)
        'color_precision': 6,  # Color precision
        'layer_difference': 16,  # Layer difference threshold
        'corner_threshold': 60,  # Corner detection threshold
        'length_threshold': 4.0,  # Minimum path length
        'max_iterations': 10,  # Maximum iterations for curve fitting
        'splice_threshold': 45,  # Path splice threshold
        'path_precision': 8  # Coordinate precision
    }

    # Merge with user-provided parameters
    params = {**default_params, **kwargs}

    print(f"Converting {input_path.name}...")
    print(f"  Parameters: colormode={params['colormode']}, filter_speckle={params['filter_speckle']}")

    try:
        # Convert image to SVG
        vtracer.convert_image_to_svg_py(
            str(input_path),
            str(output_path),
            colormode=params['colormode'],
            hierarchical=params['hierarchical'],
            mode=params['mode'],
            filter_speckle=params['filter_speckle'],
            color_precision=params['color_precision'],
            layer_difference=params['layer_difference'],
            corner_threshold=params['corner_threshold'],
            length_threshold=params['length_threshold'],
            max_iterations=params['max_iterations'],
            splice_threshold=params['splice_threshold'],
            path_precision=params['path_precision']
        )
        print(f"  ✓ Successfully created {output_path.name}")
        return True
    except Exception as e:
        print(f"  ✗ Error converting {input_path.name}: {e}")
        return False


def process_directory(input_dir='input', output_dir='output'):
    """
    Process all images in the input directory and convert them to SVG

    Args:
        input_dir: Input directory path
        output_dir: Output directory path
    """
    input_path = Path(input_dir)
    output_path = Path(output_dir)

    # Create output directory if it doesn't exist
    output_path.mkdir(exist_ok=True)

    # Supported image formats
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.tif', '.webp'}

    # Find all image files
    image_files = [
        f for f in input_path.iterdir()
        if f.is_file() and f.suffix.lower() in image_extensions
    ]

    if not image_files:
        print(f"No image files found in {input_dir}/")
        print(f"Supported formats: {', '.join(image_extensions)}")
        return

    print(f"Found {len(image_files)} image(s) to convert\n")

    successful = 0
    failed = 0

    for img_file in image_files:
        # Generate output filename
        output_file = output_path / f"{img_file.stem}.svg"

        # Convert the image
        if convert_image_to_svg(img_file, output_file):
            successful += 1
        else:
            failed += 1
        print()  # Empty line for readability

    # Print summary
    print("=" * 50)
    print(f"Conversion complete!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Output directory: {output_dir}/")
    print("=" * 50)


def main():
    """Main entry point"""
    print("=" * 50)
    print("Image to SVG Converter for Maps")
    print("=" * 50)
    print()

    # Check if custom directories are provided
    input_dir = sys.argv[1] if len(sys.argv) > 1 else 'input'
    output_dir = sys.argv[2] if len(sys.argv) > 2 else 'output2D'

    # Process the directory
    process_directory(input_dir, output_dir)


if __name__ == '__main__':
    main()
