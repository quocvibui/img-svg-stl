# Map Image to 2D/3D Converter

A Python program that converts raster map images into both 2D SVG vector graphics and 3D STL models. Transform city maps into stunning 3D visualizations with buildings at varying heights!

## Features

### 2D Conversion (Image → SVG)
- Converts multiple image formats (JPG, PNG, BMP, GIF, TIFF, WebP) to SVG
- Optimized parameters for map images
- High-quality vectorization using vtracer library
- Automatic speckle filtering to remove artifacts

### 3D Conversion (SVG → STL + OBJ + Colored OBJ+MTL)
- Extrudes 2D maps into 3D city models
- **Area-based height assignment**: Small shapes → tall buildings, large shapes → flat ground
- Creates multiple output formats:
  - **STL**: Merged mesh for 3D printing
  - **OBJ**: Separate objects (no colors)
  - **OBJ+MTL**: Separate objects with **original SVG colors** embedded
- Each building is a separate object in OBJ - edit individually in 3D software!
- Buildings appear at various heights (1-80 units) with dramatic skylines
- **Preserves exact X,Y positions** from SVG with Z for heights
- **Color preservation**: Original SVG fill colors exported to MTL materials
- Handles SVG transforms for accurate spatial layout

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Complete Pipeline (Recommended)

Run the complete pipeline to generate both 2D and 3D outputs:
```bash
python convert.py
```

This will:
1. Read all images from the `input/` folder
2. Convert them to SVG format → saved in `output2D/`
3. Convert SVG to 3D models → saved in `output3D/`
   - `.stl` file (single merged mesh for 3D printing)
   - `.obj` file (separate objects, no colors)
   - `_colored.obj` + `_colored.mtl` files (separate objects with SVG colors)

### Individual Steps

**Step 1: Image to SVG (2D)**
```bash
python image_to_svg.py
```
Creates 2D vector graphics in `output2D/` folder

**Step 2: SVG to STL (3D)**
```bash
python svg_to_stl.py
```
Creates 3D models in `output3D/` folder from SVG files in `output2D/`

## How It Works

### Stage 1: Image → SVG (2D Vectorization)
Uses **vtracer**, a high-performance image vectorization library:
1. Analyzes the raster image pixels
2. Detects edges and color regions
3. Converts them to vector paths
4. Generates optimized SVG output

**Parameters Optimized for Maps:**
- Color mode: Full color preservation
- Speckle filtering: Removes small artifacts
- Corner detection: Preserves sharp angles
- Path precision: High precision for details

### Stage 2: SVG → 3D Models (STL + OBJ)
Intelligent area-based 3D conversion:
1. Parses ALL SVG shapes, paths, rectangles, and polygons
2. Extracts SVG transform attributes (translate, etc.) for accurate positioning
3. Calculates area for each shape
4. **RADICAL height algorithm** - inverse relationship:
   - **Top 10% largest** (background, plazas) → completely flat (base height)
   - **50-90th percentile** → very low (1-8 units)
   - **10-50th percentile** → low to medium heights
   - **Bottom 10% smallest** → TALLEST buildings (skyscrapers, 48-80 units)
   - Uses logarithmic scaling for dramatic effect
5. Adds ±1 unit noise for organic variation
6. **Color Extraction**: Captures SVG fill colors (hex format)
7. Preserves exact X,Y positions from SVG, Z for height
8. Extrudes 2D shapes into 3D geometry
9. Exports three formats:
   - **STL**: Single merged mesh (for 3D printing)
   - **OBJ**: Separate named objects (no colors)
   - **OBJ+MTL**: Separate objects with original SVG colors embedded

## Supported Image Formats

- JPEG (.jpg, .jpeg)
- PNG (.png)
- BMP (.bmp)
- GIF (.gif)
- TIFF (.tiff, .tif)
- WebP (.webp)

## Output

Files are created with the same base name in each stage:
- `input/manhattan-downtown-map1.jpg` →
  - `output2D/manhattan-downtown-map1.svg` →
  - `output3D/manhattan-downtown-map1.stl` (merged mesh)
  - `output3D/manhattan-downtown-map1.obj` (separate objects, no colors)
  - `output3D/manhattan-downtown-map1_colored.obj` (separate objects with colors)
  - `output3D/manhattan-downtown-map1_colored.mtl` (material/color definitions)

## Example

```bash
# Place your map images in the input folder
cp manhattan_map.jpg input/

# Run the complete pipeline
python convert.py

# View your outputs
ls output2D/manhattan_map.svg   # 2D vector
ls output3D/manhattan_map.stl   # 3D model
```

## Viewing and Editing 3D Models

### Colored OBJ+MTL Files (Recommended - Full Colors!)
Open `_colored.obj` files to see buildings with **original SVG colors**:
- **Blender** (free, advanced 3D software)
  - File → Import → Wavefront (.obj)
  - Select the `_colored.obj` file (MTL is loaded automatically)
  - **Map lies flat!** Press Numpad 1 (Front View) to see the map from the front edge
  - Or orbit around in default view - buildings stand upward from the ground plane
  - Buildings appear with their original SVG colors!
  - Each building is selectable by name (building_0001_h45, etc.)
  - Edit, recolor, scale, or delete specific buildings
- **MeshLab** (free, mesh viewer with color support)
- **Maya, 3ds Max, Cinema 4D** (professional software)
- **Online Viewers**: [viewstl.com](https://www.viewstl.com), [3dviewer.net](https://3dviewer.net)

### Regular OBJ Files (No Colors)
Plain `.obj` files without colors - useful if you want to assign your own materials:
- Same editing capabilities as colored version
- Lighter file size (no material references)

### STL Files (Single Mesh)
Good for 3D printing or simple viewing:
- **Windows 3D Viewer** (built-in on Windows 10/11)
- **Online**: [viewstl.com](https://www.viewstl.com)
- **Cura, PrusaSlicer** (3D printing software)
- **Note**: STL uses Z-up coordinate system (standard for CAD/3D printing)

**Tips**:
- Use the `_colored.obj` file to see the map with original SVG colors preserved
- **No rotation needed!** Both formats import with correct orientation
- The MTL file contains RGB color values extracted from SVG fill attributes
- Building heights are encoded in object names (e.g., `building_0042_h68` = 68 units tall)
- In Blender, materials are automatically applied when importing the colored OBJ
- **Coordinate systems differ by format:**
  - **OBJ**: X=East-West, Y=Height (up), Z=North-South
  - **STL**: X=East-West, Y=North-South, Z=Height (up)

## Notes

- The vectorization process may take a few seconds per image depending on size and complexity
- Larger, higher-resolution images will produce more detailed SVG and STL files
- For best 3D results, use high-quality source images with clear contrast between buildings and streets
- The 3D models use area-based heights - smaller detailed shapes become taller buildings
- Heights are deterministic based on shape area (same SVG → same heights)
- X,Y coordinates are preserved exactly from SVG, Z represents building heights
- Handles SVG transform attributes for accurate spatial positioning
- STL files can be 3D printed or used in game engines, CAD software, and visualization tools

## Directory Structure

```
map_algo/
├── input/                    # Place your map images here
├── output2D/                 # 2D SVG output
├── output3D/                 # 3D STL output
├── image_to_svg.py          # Stage 1: Image → SVG
├── svg_to_stl.py            # Stage 2: SVG → STL
├── convert.py              # Complete pipeline (main file)
└── requirements.txt         # Python dependencies
```

## Algorithm Details

### Height Assignment Algorithm (RADICAL)
The 3D converter uses an **area-based inverse height algorithm** for realistic cityscapes:

1. **Area Calculation**: Measures the 2D area of each shape
2. **Statistical Analysis**: Computes percentiles (p10, p50, p90) for all shapes
3. **Inverse Height Mapping**: **Smallest shapes → tallest buildings**
   - **Largest 10%** (p90-max): Background areas, plazas → flat (1 unit)
   - **50-90th percentile**: Large blocks → very low (1-8 units)
   - **10-50th percentile**: Medium shapes → low to medium
   - **Smallest 10%** (0-p10): Individual buildings → **SKYSCRAPERS (48-80 units)**
   - **Bottom 5%**: Tiny shapes → guaranteed tall (48-80 units)
4. **Logarithmic Scaling**: Uses log10 for more dramatic height differences
5. **Noise Addition**: Adds ±1 unit variation for organic realism
6. **Color Extraction**:
   - Captures SVG `fill` attribute from each shape
   - Converts hex colors (e.g., #FF5500) to RGB (0-1 range)
   - Exports to MTL material file with proper lighting properties
7. **Coordinate Preservation & Transformation**:
   - Parses SVG `transform` attributes (e.g., `translate(x,y)`)
   - Applies transforms to all coordinates
   - **Format-specific axis mapping** for correct orientation:
     - **OBJ**: SVG X→X, SVG Y→Z, Height→Y (Y-up, standard for Blender)
     - **STL**: SVG X→X, SVG Y→Y, Height→Z (Z-up, standard for CAD/slicers)
   - Ground plane lies flat, buildings extend upward
   - Result: Both formats import correctly without rotation needed
8. **Extrusion**: Creates 3D mesh by extruding 2D polygons vertically
9. **Multi-Format Export**:
   - STL for 3D printing (Z-up)
   - OBJ (plain) for custom coloring (Y-up)
   - OBJ+MTL (colored) with original SVG colors (Y-up)

**Why This Works:**
- **Realistic**: Small detailed shapes = individual buildings → tall
- **Accurate Layout**: Positions match SVG exactly, not clustered at origin
- **Correct Orientation**: Both OBJ and STL use proper coordinate systems for their viewers
- **Natural Skylines**: Large background areas stay flat, small structures rise
- **Editable**: Each building is a separate object you can select and modify
- **Transform-aware**: Handles SVG translations, rotations, and positioning
- **Import-ready**: No rotation needed - both formats import correctly
- **Format-optimized**: OBJ uses Y-up (Blender), STL uses Z-up (CAD/slicers)
- **Consistent**: Same SVG always produces same heights (deterministic with random seed)
