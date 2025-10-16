# Map Image to 2D/3D Converter

A Python program that converts raster map images into both 2D SVG vector graphics and 3D STL models. Transform city maps into stunning 3D visualizations with buildings at varying heights!

## Features

### 2D Conversion (Image → SVG)
- Converts multiple image formats (JPG, PNG, BMP, GIF, TIFF, WebP) to SVG
- Optimized parameters for map images
- High-quality vectorization using vtracer library
- Automatic speckle filtering to remove artifacts

### 3D Conversion (SVG → STL + OBJ)
- Extrudes 2D maps into 3D city models
- **Area-based height assignment**: Small shapes → tall buildings, large shapes → flat ground
- Creates both STL (merged) and OBJ (separate objects) formats
- Each building is a separate object in OBJ - edit individually in 3D software!
- Buildings appear at various heights (1-80 units) with dramatic skylines
- **Preserves exact X,Y positions** from SVG with Z for heights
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
   - `.obj` file (separate objects for editing)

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
6. Preserves exact X,Y positions from SVG, Z for height
7. Extrudes 2D shapes into 3D geometry
8. Exports two formats:
   - **STL**: Single merged mesh (for 3D printing)
   - **OBJ**: Separate named objects (for editing in 3D software)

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
  - `output3D/manhattan-downtown-map1.obj` (separate objects)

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

### OBJ Files (Recommended - Separate Objects!)
Open `.obj` files in 3D software to edit individual buildings:
- **Blender** (free, advanced 3D software)
  - Import OBJ
  - Select individual buildings by name (building_0001_h45, etc.)
  - Assign different colors/materials to each building
  - Edit, scale, or delete specific buildings
- **MeshLab** (free, mesh viewer)
- **Maya, 3ds Max, Cinema 4D** (professional software)

### STL Files (Single Mesh)
Good for 3D printing or simple viewing:
- **Windows 3D Viewer** (built-in on Windows 10/11)
- **Online**: [viewstl.com](https://www.viewstl.com)
- **Cura, PrusaSlicer** (3D printing software)

**Tip**: Use the OBJ file if you want to color buildings differently or edit the city layout. The file includes building heights in the object names (e.g., `building_0042_h68` = 68 units tall)!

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
6. **Coordinate Preservation**:
   - Parses SVG `transform` attributes (e.g., `translate(x,y)`)
   - Applies transforms to all coordinates
   - X,Y positions preserved exactly from SVG
   - Z axis used exclusively for building heights
7. **Extrusion**: Creates 3D mesh by extruding 2D polygons vertically
8. **Separate Export**: Each building saved as named object in OBJ file

**Why This Works:**
- **Realistic**: Small detailed shapes = individual buildings → tall
- **Accurate Layout**: X,Y positions match SVG exactly, not clustered at origin
- **Natural Skylines**: Large background areas stay flat, small structures rise
- **Editable**: Each building is a separate object you can select and modify
- **Transform-aware**: Handles SVG translations, rotations, and positioning
- **Consistent**: Same SVG always produces same heights (deterministic with random seed)
