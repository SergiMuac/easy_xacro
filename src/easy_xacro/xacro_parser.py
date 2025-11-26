"""Parser to extract xacro arguments from xacro files and handle URDF operations."""

import re
import os
import shutil
from pathlib import Path
from typing import Dict, Optional, List, Tuple
from urllib.parse import unquote, urlparse
import xml.etree.ElementTree as ET


class XacroArgument:
    """Represents a xacro argument with its name and default value."""
    
    def __init__(self, name: str, default: Optional[str] = None):
        self.name = name
        self.default = default
    
    def __repr__(self):
        return f"XacroArgument(name='{self.name}', default={self.default})"


def parse_xacro_arguments(xacro_file_path: str) -> Dict[str, XacroArgument]:
    """
    Parse a xacro file to extract all xacro:arg declarations.
    
    Args:
        xacro_file_path: Path to the xacro file
        
    Returns:
        Dictionary mapping argument names to XacroArgument objects
    """
    xacro_path = Path(xacro_file_path)
    
    if not xacro_path.exists():
        raise FileNotFoundError(f"Xacro file not found: {xacro_file_path}")
    
    arguments = {}
    
    # Read the xacro file
    with open(xacro_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Pattern to match xacro:arg declarations
    # Matches: <xacro:arg name="arg_name" default="value"/>
    # or: <xacro:arg name="arg_name"/>
    arg_pattern = r'<xacro:arg\s+name\s*=\s*["\']([^"\']+)["\'](?:\s+default\s*=\s*["\']([^"\']*)["\'])?\s*/?>'
    
    matches = re.finditer(arg_pattern, content, re.MULTILINE)
    
    for match in matches:
        arg_name = match.group(1)
        default_value = match.group(2) if match.group(2) is not None else None
        arguments[arg_name] = XacroArgument(arg_name, default_value)
    
    return arguments


def convert_xacro_to_urdf(xacro_file_path: str, output_path: str, 
                          arguments: Dict[str, str] = None) -> bool:
    """
    Convert a xacro file to URDF using xacrodoc.
    
    Args:
        xacro_file_path: Path to input xacro file
        output_path: Path to output URDF file
        arguments: Dictionary of argument name to value mappings
        
    Returns:
        True if successful, False otherwise
    """
    try:
        from xacrodoc import XacroDoc
        
        # Create XacroDoc instance with subargs parameter
        if arguments:
            doc = XacroDoc.from_file(xacro_file_path, subargs=arguments)
        else:
            doc = XacroDoc.from_file(xacro_file_path)
        
        # Convert and save to file
        doc.to_urdf_file(output_path)
        
        return True
        
    except Exception as e:
        print(f"Error converting xacro to URDF: {e}")
        return False


def resolve_mesh_path(mesh_path: str, xacro_dir: Path) -> Optional[Path]:
    """
    Resolve a mesh path to an absolute path.
    
    Handles:
    - file:// URIs
    - Absolute paths
    - Relative paths (relative to xacro file)
    - package:// URIs (tries to resolve from common locations)
    
    Args:
        mesh_path: The mesh path from URDF
        xacro_dir: Directory containing the original xacro file
        
    Returns:
        Resolved absolute path or None if not found
    """
    mesh_path = mesh_path.strip()
    
    # Handle file:// URIs
    if mesh_path.startswith('file://'):
        # Parse the file URI and convert to path
        parsed = urlparse(mesh_path)
        # Decode URL encoding (e.g., %20 -> space)
        file_path = unquote(parsed.path)
        # On Windows, file:///C:/path becomes /C:/path, need to remove leading /
        if os.name == 'nt' and file_path.startswith('/') and ':' in file_path:
            file_path = file_path[1:]
        path = Path(file_path)
        return path if path.exists() else None
    
    # Handle package:// paths
    if mesh_path.startswith('package://'):
        # Remove package:// prefix
        relative_path = mesh_path.replace('package://', '')
        # Try to find from xacro directory upwards
        current_dir = xacro_dir
        for _ in range(5):  # Search up to 5 levels up
            potential_path = current_dir / relative_path
            if potential_path.exists():
                return potential_path.resolve()
            # Also try removing the first component (package name)
            parts = relative_path.split('/', 1)
            if len(parts) > 1:
                potential_path = current_dir / parts[1]
                if potential_path.exists():
                    return potential_path.resolve()
            current_dir = current_dir.parent
        return None
    
    # Handle absolute paths
    path = Path(mesh_path)
    if path.is_absolute():
        return path if path.exists() else None
    
    # Handle relative paths (relative to xacro directory)
    resolved_path = (xacro_dir / path).resolve()
    return resolved_path if resolved_path.exists() else None


def extract_mesh_files(urdf_path: str, xacro_path: str) -> List[Tuple[str, Path]]:
    """
    Extract all mesh file references from a URDF file.
    
    Args:
        urdf_path: Path to the URDF file
        xacro_path: Path to the original xacro file (for resolving relative paths)
        
    Returns:
        List of tuples (original_path_in_urdf, resolved_absolute_path)
    """
    xacro_dir = Path(xacro_path).parent
    mesh_files = []
    
    try:
        tree = ET.parse(urdf_path)
        root = tree.getroot()
        
        # Find all mesh elements
        for mesh in root.iter('mesh'):
            filename = mesh.get('filename')
            if filename:
                resolved_path = resolve_mesh_path(filename, xacro_dir)
                if resolved_path:
                    mesh_files.append((filename, resolved_path))
                else:
                    print(f"Warning: Could not resolve mesh path: {filename}")
        
        return mesh_files
    
    except Exception as e:
        print(f"Error parsing URDF: {e}")
        return []


def create_standalone_package(urdf_path: str, xacro_path: str, 
                              output_dir: str, package_name: str = None) -> bool:
    """
    Create a standalone package with URDF and all mesh files.
    
    Args:
        urdf_path: Path to the URDF file
        xacro_path: Path to the original xacro file
        output_dir: Directory to create the package
        package_name: Name for the package (default: URDF filename)
        
    Returns:
        True if successful, False otherwise
    """
    try:
        output_path = Path(output_dir)
        urdf_file = Path(urdf_path)
        
        # Use URDF filename as package name if not provided
        if not package_name:
            package_name = urdf_file.stem
        
        # Create package directory structure
        package_dir = output_path / package_name
        meshes_dir = package_dir / "meshes"
        
        package_dir.mkdir(parents=True, exist_ok=True)
        meshes_dir.mkdir(exist_ok=True)
        
        # Extract mesh files from URDF
        mesh_files = extract_mesh_files(str(urdf_file), xacro_path)
        
        if not mesh_files:
            print("Warning: No mesh files found or resolved in URDF")
            # Continue anyway to create the package with just the URDF
        
        # Copy mesh files and track their new names
        mesh_mapping = {}  # original_path -> new_relative_path
        copied_files = set()  # Track unique filenames to avoid overwriting
        
        for original_path, resolved_path in mesh_files:
            if not resolved_path.exists():
                print(f"Warning: Mesh file not found: {resolved_path}")
                continue
            
            # Create unique filename if needed
            base_name = resolved_path.name
            new_name = base_name
            counter = 1
            while new_name in copied_files:
                stem = resolved_path.stem
                suffix = resolved_path.suffix
                new_name = f"{stem}_{counter}{suffix}"
                counter += 1
            
            copied_files.add(new_name)
            
            # Copy mesh file
            dest_path = meshes_dir / new_name
            shutil.copy2(resolved_path, dest_path)
            
            # Store mapping with relative path
            mesh_mapping[original_path] = f"meshes/{new_name}"
            print(f"Copied: {resolved_path.name} -> {new_name}")
        
        # Read URDF content
        with open(urdf_file, 'r', encoding='utf-8') as f:
            urdf_content = f.read()
        
        # Update mesh paths in URDF
        for original_path, new_relative_path in mesh_mapping.items():
            # Escape special regex characters in the path, but preserve the path structure
            # We need to handle both the attribute value format
            escaped_path = re.escape(original_path)
            # Replace in filename attribute
            urdf_content = re.sub(
                f'filename=["\']?{escaped_path}["\']?',
                f'filename="{new_relative_path}"',
                urdf_content
            )
        
        # Save updated URDF
        output_urdf_path = package_dir / urdf_file.name
        with open(output_urdf_path, 'w', encoding='utf-8') as f:
            f.write(urdf_content)
        
        print(f"\nStandalone package created at: {package_dir}")
        print(f"- URDF: {urdf_file.name}")
        print(f"- Meshes: {len(copied_files)} files in meshes/")
        
        return True
        
    except Exception as e:
        print(f"Error creating standalone package: {e}")
        import traceback
        traceback.print_exc()
        return False
