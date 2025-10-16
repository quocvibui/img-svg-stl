#!/usr/bin/env python3
"""
[HELPER SCRIPT - Stage 2] SVG to STL Converter

This script is called automatically by convert.py
You can also run it standalone: python svg_to_stl.py

Converts 2D SVG maps to 3D STL models with building heights
"""

import os
import sys
import numpy as np
from pathlib import Path
from xml.etree import ElementTree as ET
import re
from stl import mesh
from shapely.geometry import Polygon, MultiPolygon, box
from shapely.ops import unary_union
from shapely import affinity
import random


class SVGToSTLConverter:
    def __init__(self, base_height=1.0, min_building_height=5.0, max_building_height=80.0):
        """
        Initialize the SVG to STL converter

        Args:
            base_height: Height of the base/ground plane
            min_building_height: Minimum height for buildings
            max_building_height: Maximum height for buildings (skyscrapers)
        """
        self.base_height = base_height
        self.min_building_height = min_building_height
        self.max_building_height = max_building_height
        self.shapes_with_heights = []

    def parse_svg(self, svg_path):
        """Parse SVG file and extract shapes with their properties"""
        tree = ET.parse(svg_path)
        root = tree.getroot()

        # Extract namespace
        ns = {'svg': 'http://www.w3.org/2000/svg'}

        # Get SVG dimensions
        width = self._parse_dimension(root.get('width', '1000'))
        height = self._parse_dimension(root.get('height', '1000'))

        viewbox = root.get('viewBox')
        if viewbox:
            vb_parts = viewbox.split()
            width = float(vb_parts[2])
            height = float(vb_parts[3])

        print(f"  SVG dimensions: {width}x{height}")

        shapes = []

        # Parse paths
        for path in root.iter('{http://www.w3.org/2000/svg}path'):
            d = path.get('d')
            fill = path.get('fill', '#000000')
            transform = path.get('transform', '')
            if d:
                shapes.append({
                    'type': 'path',
                    'data': d,
                    'fill': fill,
                    'transform': transform,
                    'element': path
                })

        # Parse rectangles
        for rect in root.iter('{http://www.w3.org/2000/svg}rect'):
            x = float(rect.get('x', 0))
            y = float(rect.get('y', 0))
            w = float(rect.get('width', 0))
            h = float(rect.get('height', 0))
            fill = rect.get('fill', '#000000')
            transform = rect.get('transform', '')
            shapes.append({
                'type': 'rect',
                'bounds': (x, y, w, h),
                'fill': fill,
                'transform': transform
            })

        # Parse polygons
        for poly in root.iter('{http://www.w3.org/2000/svg}polygon'):
            points = poly.get('points', '')
            fill = poly.get('fill', '#000000')
            transform = poly.get('transform', '')
            if points:
                shapes.append({
                    'type': 'polygon',
                    'points': points,
                    'fill': fill,
                    'transform': transform
                })

        print(f"  Found {len(shapes)} shapes in SVG")
        return shapes, width, height

    def _parse_dimension(self, dim_str):
        """Parse dimension string (e.g., '100px', '100', '10cm')"""
        match = re.match(r'([\d.]+)', str(dim_str))
        if match:
            return float(match.group(1))
        return 1000.0

    def _parse_transform(self, transform_str):
        """
        Parse SVG transform attribute and return translation offsets
        Currently supports translate(x,y) transforms
        Returns: (tx, ty) tuple with translation offsets
        """
        if not transform_str:
            return (0, 0)

        # Match translate(x,y) or translate(x, y)
        match = re.search(r'translate\s*\(\s*(-?\d+\.?\d*)\s*,?\s*(-?\d+\.?\d*)\s*\)', transform_str)
        if match:
            tx = float(match.group(1))
            ty = float(match.group(2))
            return (tx, ty)

        return (0, 0)

    def _apply_transform(self, coords, transform_str):
        """
        Apply SVG transform to a list of coordinates
        Args:
            coords: List of (x, y) tuples
            transform_str: SVG transform attribute string
        Returns:
            List of transformed (x, y) tuples
        """
        tx, ty = self._parse_transform(transform_str)
        if tx == 0 and ty == 0:
            return coords

        # Apply translation to all coordinates
        return [(x + tx, y + ty) for x, y in coords]

    def _parse_path_to_polygons(self, path_data):
        """
        Convert SVG path data to multiple polygon coordinates
        Handles compound paths with multiple M (Move) commands
        Each M command starts a new sub-polygon
        """
        polygons = []

        # Normalize whitespace
        path_data = re.sub(r'\s+', ' ', path_data.strip())
        path_data = re.sub(r',', ' ', path_data)  # Replace commas with spaces

        # Split by M or m commands (start of new subpath)
        # Keep the M/m in the result
        subpaths = re.split(r'([Mm])', path_data)

        # Process subpaths (pairs of: delimiter + data)
        for i in range(1, len(subpaths), 2):
            if i + 1 >= len(subpaths):
                break

            # Extract numbers from this subpath
            subpath_data = subpaths[i + 1]
            numbers = re.findall(r'-?\d+\.?\d*', subpath_data)

            if len(numbers) >= 4:  # Need at least 2 points (x,y pairs)
                coords = []
                for j in range(0, len(numbers) - 1, 2):
                    try:
                        x = float(numbers[j])
                        y = float(numbers[j + 1])
                        coords.append((x, y))
                    except (ValueError, IndexError):
                        continue

                if len(coords) >= 3:  # Valid polygon needs at least 3 points
                    polygons.append(coords)

        return polygons

    def _calculate_shape_area(self, coords):
        """Calculate approximate area of a shape"""
        if not coords or len(coords) < 3:
            return 0
        try:
            poly = Polygon(coords)
            return poly.area if poly.is_valid else 0
        except:
            return 0

    def assign_heights(self, shapes, width, height):
        """
        Assign heights based on AREA SIZE
        Small shapes = tall buildings (individual structures)
        Large shapes = flat/low (background, plazas, large blocks)
        """
        shapes_with_heights = []

        # First pass: calculate areas for all shapes
        shape_areas = []
        for shape in shapes:
            coords = None

            if shape['type'] == 'path':
                polygons = self._parse_path_to_polygons(shape['data'])
                if polygons:
                    coords = self._apply_transform(polygons[0], shape.get('transform', ''))
            elif shape['type'] == 'rect':
                x, y, w, h = shape['bounds']
                coords = [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]
                coords = self._apply_transform(coords, shape.get('transform', ''))
            elif shape['type'] == 'polygon':
                points_str = shape['points']
                coords = []
                numbers = re.findall(r'-?\d+\.?\d*', points_str)
                for i in range(0, len(numbers)-1, 2):
                    coords.append((float(numbers[i]), float(numbers[i+1])))
                coords = self._apply_transform(coords, shape.get('transform', ''))

            area = self._calculate_shape_area(coords) if coords else 0
            shape_areas.append(area)

        # Calculate area statistics for normalization
        valid_areas = [a for a in shape_areas if a > 0]
        if not valid_areas:
            # Fallback to random if no valid areas
            for shape in shapes:
                shape['height'] = random.uniform(self.min_building_height, self.max_building_height)
                shapes_with_heights.append(shape)
            return shapes_with_heights

        # Sort areas to find percentiles
        sorted_areas = sorted(valid_areas)
        max_area = sorted_areas[-1]
        min_area = sorted_areas[0]
        p10 = sorted_areas[int(len(sorted_areas) * 0.10)]
        p50 = sorted_areas[int(len(sorted_areas) * 0.50)]
        p90 = sorted_areas[int(len(sorted_areas) * 0.90)]

        print(f"  Area stats: min={min_area:.1f}, p10={p10:.1f}, median={p50:.1f}, p90={p90:.1f}, max={max_area:.1f}")
        print(f"  Using RADICAL algorithm: smallest shapes → tallest buildings")

        # Second pass: assign heights based on area - EXTREME INVERSE RELATIONSHIP
        for idx, (shape, area) in enumerate(zip(shapes, shape_areas)):
            if area <= 0:
                # Invalid shape, make it flat
                final_height = self.base_height
            else:
                # Use logarithmic scale for more radical effect
                # This makes small differences in small areas much more impactful
                log_area = np.log10(area + 1)
                log_max = np.log10(max_area + 1)
                log_ratio = log_area / log_max

                # EXTREME INVERSE: smallest → tallest
                # Invert and apply power function for radical effect
                inverse_ratio = (1.0 - log_ratio) ** 1.5  # Power of 1.5 for more extreme curve

                # Map to height ranges
                if area >= p90:
                    # Top 10% largest shapes → completely flat (background)
                    final_height = self.base_height

                elif area >= p50:
                    # 50-90th percentile → very low (1-8 units)
                    final_height = random.uniform(self.base_height, 8)

                elif area >= p10:
                    # 10-50th percentile → low to medium
                    # Use inverse ratio for height
                    final_height = random.uniform(
                        self.min_building_height,
                        self.max_building_height * 0.4 * inverse_ratio
                    )

                else:
                    # Bottom 10% (smallest shapes) → TALLEST BUILDINGS
                    # These tiny shapes become skyscrapers!

                    # Extra boost for very tiny shapes
                    if area <= p10 * 0.5:  # Bottom 5%
                        # Super tiny → guaranteed tall
                        final_height = random.uniform(
                            self.max_building_height * 0.6,
                            self.max_building_height
                        )
                    else:
                        # Small but not tiny → tall with variation
                        final_height = random.uniform(
                            self.max_building_height * 0.4 * inverse_ratio,
                            self.max_building_height * 0.9 * inverse_ratio
                        )

                # Add noise for organic variation (smaller for tiny shapes)
                noise = random.uniform(-1, 1)
                final_height = max(self.base_height, final_height + noise)

            # Ensure within bounds
            final_height = max(self.base_height, min(final_height, self.max_building_height))

            shape['height'] = final_height
            shapes_with_heights.append(shape)

        return shapes_with_heights

    def _hex_to_rgb(self, hex_color):
        """Convert hex color to RGB tuple"""
        hex_color = hex_color.lstrip('#')
        if len(hex_color) == 3:
            hex_color = ''.join([c*2 for c in hex_color])
        try:
            return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        except:
            return (128, 128, 128)  # Default gray

    def create_base_plane(self, width, height):
        """
        Create a base plane for the map
        Coordinate system: X=horizontal, Y=height(up), Z=depth
        The ground plane is at Y=0
        """
        vertices = np.array([
            [0, 0, 0],           # Top-left corner
            [width, 0, 0],       # Top-right corner
            [width, 0, height],  # Bottom-right corner
            [0, 0, height]       # Bottom-left corner
        ])

        faces = np.array([
            [0, 1, 2],
            [0, 2, 3]
        ])

        return vertices, faces

    def extrude_shape(self, coords, height, svg_height):
        """
        Extrude a 2D shape to 3D
        Coordinate system: X=horizontal, Y=height (up), Z=depth
        This makes the map lie flat when viewed from front in 3D apps
        """
        if len(coords) < 3:
            return None, None

        try:
            # Create polygon
            poly = Polygon(coords)
            if not poly.is_valid or poly.is_empty:
                return None, None

            # Simplify to reduce complexity
            poly = poly.simplify(0.5, preserve_topology=True)

            # Get exterior coordinates
            exterior_coords = list(poly.exterior.coords)
            n_points = len(exterior_coords) - 1  # Last point repeats first

            vertices = []
            faces = []

            # Create bottom vertices (y=0)
            # Map: SVG_x → 3D_x, SVG_y → 3D_z, height → 3D_y
            for x, y in exterior_coords[:-1]:
                vertices.append([x, 0, y])

            # Create top vertices (y=height)
            for x, y in exterior_coords[:-1]:
                vertices.append([x, height, y])

            # Create bottom face (triangulate)
            if n_points >= 3:
                for i in range(1, n_points - 1):
                    faces.append([0, i, i + 1])

            # Create top face (triangulate)
            if n_points >= 3:
                for i in range(1, n_points - 1):
                    faces.append([n_points, n_points + i + 1, n_points + i])

            # Create side faces
            for i in range(n_points):
                next_i = (i + 1) % n_points
                # Two triangles per side
                faces.append([i, next_i, n_points + i])
                faces.append([next_i, n_points + next_i, n_points + i])

            return np.array(vertices), np.array(faces)

        except Exception as e:
            print(f"    Warning: Could not extrude shape: {e}")
            return None, None

    def convert(self, svg_path, stl_path):
        """Convert SVG to STL and OBJ (with separate objects)"""
        print(f"Converting {Path(svg_path).name} to 3D...")

        # Parse SVG
        shapes, width, height = self.parse_svg(svg_path)

        if not shapes:
            print("  No shapes found in SVG")
            return False

        # Assign heights
        shapes_with_heights = self.assign_heights(shapes, width, height)

        # Store individual buildings for OBJ export
        individual_buildings = []

        # Collect all vertices and faces for combined STL
        all_vertices = []
        all_faces = []
        vertex_offset = 0

        # Add base plane
        base_vertices, base_faces = self.create_base_plane(width, height)
        all_vertices.append(base_vertices)
        all_faces.append(base_faces)
        vertex_offset += len(base_vertices)

        # Process each shape
        successful_shapes = 0
        building_counter = 0
        for idx, shape in enumerate(shapes_with_heights):
            coords_list = []

            if shape['type'] == 'path':
                # Extract ALL polygons from compound paths (multiple M commands)
                polygons = self._parse_path_to_polygons(shape['data'])
                # Apply transform to each polygon
                coords_list = [self._apply_transform(poly, shape.get('transform', '')) for poly in polygons]
            elif shape['type'] == 'rect':
                x, y, w, h = shape['bounds']
                coords = [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]
                coords = self._apply_transform(coords, shape.get('transform', ''))
                coords_list = [coords]
            elif shape['type'] == 'polygon':
                points_str = shape['points']
                coords = []
                numbers = re.findall(r'-?\d+\.?\d*', points_str)
                for i in range(0, len(numbers)-1, 2):
                    coords.append((float(numbers[i]), float(numbers[i+1])))
                if coords:
                    coords = self._apply_transform(coords, shape.get('transform', ''))
                    coords_list = [coords]

            # Process each polygon/subpath separately
            for coords in coords_list:
                if coords and len(coords) >= 3:
                    vertices, faces = self.extrude_shape(coords, shape['height'], height)
                    if vertices is not None and faces is not None and len(faces) > 0:
                        # Store for OBJ export (separate objects)
                        individual_buildings.append({
                            'name': f'building_{building_counter:05d}_h{int(shape["height"])}',
                            'vertices': vertices.copy(),
                            'faces': faces.copy(),
                            'height': shape['height'],
                            'color': shape.get('fill', '#808080')  # Store SVG color
                        })

                        # Add to combined mesh for STL
                        all_vertices.append(vertices)
                        all_faces.append(faces + vertex_offset)
                        vertex_offset += len(vertices)
                        successful_shapes += 1
                        building_counter += 1

        print(f"  Successfully extruded {successful_shapes}/{len(shapes_with_heights)} shapes")

        if not all_faces:
            print("  No valid 3D geometry created")
            return False

        # Debug: Check coordinate ranges
        if successful_shapes > 0:
            all_x = []
            all_y = []
            for building in individual_buildings:
                for v in building['vertices']:
                    all_x.append(v[0])
                    all_y.append(v[1])
            if all_x and all_y:
                print(f"  Coordinate ranges: X=[{min(all_x):.1f}, {max(all_x):.1f}], Y=[{min(all_y):.1f}, {max(all_y):.1f}]")

        # Save OBJ with separate objects (no colors)
        obj_path = str(stl_path).replace('.stl', '.obj')
        self._export_obj(obj_path, individual_buildings, base_vertices, base_faces)
        print(f"  ✓ Successfully created {Path(obj_path).name} with {len(individual_buildings)} separate objects")

        # Save colored OBJ+MTL with materials
        colored_obj_path = str(stl_path).replace('.stl', '_colored.obj')
        mtl_path = str(stl_path).replace('.stl', '_colored.mtl')
        self._export_obj_with_materials(colored_obj_path, mtl_path, individual_buildings, base_vertices, base_faces)
        self._export_mtl(mtl_path, individual_buildings)
        print(f"  ✓ Successfully created {Path(colored_obj_path).name} + {Path(mtl_path).name} (colored)")

        # Combine all vertices and faces for STL
        combined_vertices = np.vstack(all_vertices)
        combined_faces = np.vstack(all_faces)

        # Transform vertices from Y-up to Z-up for STL (CAD/3D printing standard)
        # Current: X=horizontal, Y=height, Z=depth
        # Target: X=horizontal, Y=depth, Z=height
        # Transformation: [x, y, z] -> [x, z, y]
        stl_vertices = combined_vertices.copy()
        stl_vertices[:, [1, 2]] = stl_vertices[:, [2, 1]]  # Swap Y and Z

        # Create mesh
        stl_mesh = mesh.Mesh(np.zeros(len(combined_faces), dtype=mesh.Mesh.dtype))
        for i, face in enumerate(combined_faces):
            for j in range(3):
                stl_mesh.vectors[i][j] = stl_vertices[face[j]]

        # Save STL
        stl_mesh.save(stl_path)
        print(f"  ✓ Successfully created {Path(stl_path).name} (merged mesh)")
        print(f"    Triangles: {len(combined_faces)}")
        print(f"    Buildings: {len(individual_buildings)}")
        print(f"    Dimensions: {width:.1f} x {height:.1f} x {self.max_building_height:.1f}")

        return True

    def _export_obj(self, obj_path, buildings, base_vertices, base_faces):
        """Export as OBJ file with separate named objects (no materials)"""
        with open(obj_path, 'w') as f:
            f.write("# City Map 3D Model\n")
            f.write("# Generated from SVG\n\n")

            vertex_offset = 1  # OBJ indices start at 1

            # Write base plane
            f.write("o base_plane\n")
            for v in base_vertices:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
            for face in base_faces:
                f.write(f"f {face[0]+vertex_offset} {face[1]+vertex_offset} {face[2]+vertex_offset}\n")
            f.write("\n")
            vertex_offset += len(base_vertices)

            # Write each building as a separate object
            for building in buildings:
                f.write(f"o {building['name']}\n")

                # Write vertices
                for v in building['vertices']:
                    f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")

                # Write faces
                for face in building['faces']:
                    f.write(f"f {face[0]+vertex_offset} {face[1]+vertex_offset} {face[2]+vertex_offset}\n")

                f.write("\n")
                vertex_offset += len(building['vertices'])

    def _export_obj_with_materials(self, obj_path, mtl_path, buildings, base_vertices, base_faces):
        """Export as OBJ file with MTL materials for colors"""
        mtl_filename = Path(mtl_path).name

        with open(obj_path, 'w') as f:
            f.write("# City Map 3D Model (Colored)\n")
            f.write("# Generated from SVG with original colors\n")
            f.write(f"mtllib {mtl_filename}\n\n")

            vertex_offset = 1  # OBJ indices start at 1

            # Write base plane (gray material)
            f.write("o base_plane\n")
            f.write("usemtl base_material\n")
            for v in base_vertices:
                f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
            for face in base_faces:
                f.write(f"f {face[0]+vertex_offset} {face[1]+vertex_offset} {face[2]+vertex_offset}\n")
            f.write("\n")
            vertex_offset += len(base_vertices)

            # Write each building as a separate object with its material
            for idx, building in enumerate(buildings):
                material_name = f"material_{idx}"

                f.write(f"o {building['name']}\n")
                f.write(f"usemtl {material_name}\n")

                # Write vertices
                for v in building['vertices']:
                    f.write(f"v {v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")

                # Write faces
                for face in building['faces']:
                    f.write(f"f {face[0]+vertex_offset} {face[1]+vertex_offset} {face[2]+vertex_offset}\n")

                f.write("\n")
                vertex_offset += len(building['vertices'])

    def _export_mtl(self, mtl_path, buildings):
        """Export MTL material file with colors from SVG"""
        with open(mtl_path, 'w') as f:
            f.write("# City Map 3D Model Materials\n")
            f.write("# Colors extracted from SVG\n\n")

            # Base plane material (gray)
            f.write("newmtl base_material\n")
            f.write("Ka 0.5 0.5 0.5\n")  # Ambient color
            f.write("Kd 0.7 0.7 0.7\n")  # Diffuse color
            f.write("Ks 0.2 0.2 0.2\n")  # Specular color
            f.write("Ns 10.0\n")          # Specular exponent
            f.write("d 1.0\n\n")          # Dissolve (opacity)

            # Create material for each building
            for idx, building in enumerate(buildings):
                material_name = f"material_{idx}"
                color_hex = building.get('color', '#808080')

                # Convert hex to RGB (0-1 range)
                rgb = self._hex_to_rgb(color_hex)
                r, g, b = rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0

                f.write(f"newmtl {material_name}\n")
                f.write(f"Ka {r:.6f} {g:.6f} {b:.6f}\n")  # Ambient
                f.write(f"Kd {r:.6f} {g:.6f} {b:.6f}\n")  # Diffuse (main color)
                f.write(f"Ks 0.3 0.3 0.3\n")              # Specular
                f.write(f"Ns 20.0\n")                      # Specular exponent
                f.write(f"d 1.0\n")                        # Opacity
                f.write("\n")


def process_directory(input_dir='output2D', output_dir='output3D'):
    """Process all SVG files and convert to STL"""
    input_path = Path(input_dir)
    output_path = Path(output_dir)

    # Create output directory
    output_path.mkdir(exist_ok=True)

    # Find all SVG files
    svg_files = list(input_path.glob('*.svg'))

    if not svg_files:
        print(f"No SVG files found in {input_dir}/")
        return

    print(f"Found {len(svg_files)} SVG file(s) to convert\n")

    converter = SVGToSTLConverter(
        base_height=1.0,
        min_building_height=5.0,
        max_building_height=80.0  # Increased for more dramatic skyline
    )

    successful = 0
    failed = 0

    for svg_file in svg_files:
        stl_file = output_path / f"{svg_file.stem}.stl"

        try:
            if converter.convert(svg_file, stl_file):
                successful += 1
            else:
                failed += 1
        except Exception as e:
            print(f"  ✗ Error: {e}")
            failed += 1
        print()

    print("=" * 50)
    print(f"3D Conversion complete!")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Output directory: {output_dir}/")
    print("=" * 50)


def main():
    print("=" * 50)
    print("SVG to STL Converter for City Maps")
    print("=" * 50)
    print()

    input_dir = sys.argv[1] if len(sys.argv) > 1 else 'output2D'
    output_dir = sys.argv[2] if len(sys.argv) > 2 else 'output3D'

    process_directory(input_dir, output_dir)


if __name__ == '__main__':
    main()
