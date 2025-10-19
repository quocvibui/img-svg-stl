# Map to 3D Converter

Convert map images into 2D vector graphics (SVG) and 3D models (STL, OBJ) with realistic building heights.

## Features

- Converts raster images to SVG vector graphics
- Generates 3D city models with area-based height assignment
- Small shapes become tall buildings, large areas stay flat
- Multiple export formats: STL (3D printing), OBJ, OBJ+MTL (with colors)
- Each building is a separate, editable object

## Installation

```bash
pip install -r requirements.txt
```

## Usage

Place your map images in the `input/` folder and run:

```bash
python convert.py
```

This generates:
- `output2D/*.svg` - 2D vector graphics
- `output3D/*.stl` - Single merged mesh for 3D printing
- `output3D/*.obj` - Separate objects without colors
- `output3D/*_colored.obj` + `*_colored.mtl` - Separate objects with original SVG colors

### Individual Steps

```bash
# Step 1: Image to SVG
python image_to_svg.py

# Step 2: SVG to 3D
python svg_to_stl.py
```

## Supported Formats

Input: JPEG, PNG, BMP, GIF, TIFF, WebP

Output: SVG, STL, OBJ, MTL

## Viewing 3D Models

- Blender (free) - Import the `_colored.obj` file for full color support
- Windows 3D Viewer - Built-in STL viewer
- Online: [viewstl.com](https://www.viewstl.com), [3dviewer.net](https://3dviewer.net)
- 3D Printing: Cura, PrusaSlicer

## How It Works

1. Vectorizes raster images using vtracer library
2. Calculates area for each shape in the SVG
3. Assigns heights inversely - smallest shapes get tallest heights
4. Preserves exact X,Y coordinates and SVG colors
5. Extrudes 2D shapes into 3D geometry
6. Exports to multiple 3D formats

The height algorithm creates realistic cityscapes where individual buildings (small shapes) are tall, while background areas (large shapes) remain flat.

## Directory Structure

```
map_algo/
├── input/           # Place map images here
├── output2D/        # 2D SVG output
├── output3D/        # 3D model output
├── convert.py       # Main script
├── image_to_svg.py  # Image to SVG converter
└── svg_to_stl.py    # SVG to 3D converter
```
