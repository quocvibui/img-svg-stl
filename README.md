# Map Image to SVG Converter

A Python program that converts raster map images to SVG (Scalable Vector Graphics) format using advanced vectorization algorithms.

## Features

- Converts multiple image formats (JPG, PNG, BMP, GIF, TIFF, WebP) to SVG
- Optimized parameters for map images
- Batch processing of all images in input folder
- High-quality vectorization using vtracer library
- Automatic speckle filtering to remove artifacts

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

Simply run the script:
```bash
python image_to_svg.py
```

This will:
1. Read all images from the `input/` folder
2. Convert them to SVG format
3. Save the results in the `output/` folder

### Custom Directories

You can specify custom input/output directories:
```bash
python image_to_svg.py /path/to/input /path/to/output
```

## How It Works

The program uses **vtracer**, a high-performance image vectorization library that:
1. Analyzes the raster image pixels
2. Detects edges and color regions
3. Converts them to vector paths
4. Generates optimized SVG output

### Parameters Optimized for Maps

- **Color mode**: Full color preservation
- **Speckle filtering**: Removes small artifacts common in scanned maps
- **Corner detection**: Preserves sharp angles in map features
- **Path precision**: High precision for accurate map details

## Supported Image Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- BMP (.bmp)
- GIF (.gif)
- TIFF (.tiff, .tif)
- WebP (.webp)

## Output

SVG files are created with the same base name as the input images. For example:
- `input/manhattan-downtown-map1.jpg` → `output/manhattan-downtown-map1.svg`

## Example

```bash
# Place your map images in the input folder
cp my_map.jpg input/

# Run the converter
python image_to_svg.py

# Find your SVG in the output folder
ls output/my_map.svg
```

## Notes

- The vectorization process may take a few seconds per image depending on image size and complexity
- Larger, higher-resolution images will produce more detailed SVG files
- For best results, use high-quality source images with clear contrast
