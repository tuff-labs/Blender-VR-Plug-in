"""
Advanced file handling utilities for VR export
High-performance file I/O with compression and optimization
"""

import os
import json
import gzip
import shutil
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from ..core.logging_manager import get_logger


class FileManager:
    """High-performance file management for VR exports"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        self._temp_files: List[str] = []
    
    def create_export_directory(self, export_path: str, platform: str) -> str:
        """
        Create organized export directory structure
        
        Args:
            export_path: Base export path
            platform: Target VR platform
            
        Returns:
            Full path to created directory
        """
        # Resolve relative paths
        full_path = os.path.abspath(os.path.expanduser(export_path))
        
        # Create platform-specific subdirectory
        platform_dir = os.path.join(full_path, platform.lower())
        
        # Create directory structure
        subdirs = ['models', 'textures', 'materials', 'animations', 'configs']
        
        try:
            os.makedirs(platform_dir, exist_ok=True)
            
            for subdir in subdirs:
                os.makedirs(os.path.join(platform_dir, subdir), exist_ok=True)
            
            self.logger.info(f"Created export directory: {platform_dir}")
            return platform_dir
            
        except OSError as e:
            self.logger.error(f"Failed to create export directory: {str(e)}")
            raise
    
    def write_json(self, filepath: str, data: Dict[str, Any], compressed: bool = False) -> None:
        """
        Write JSON data with optional compression
        
        Args:
            filepath: Output file path
            data: Data to write
            compressed: Whether to use gzip compression
        """
        try:
            json_str = json.dumps(data, indent=2, ensure_ascii=False)
            
            if compressed:
                filepath += '.gz'
                with gzip.open(filepath, 'wt', encoding='utf-8') as f:
                    f.write(json_str)
            else:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(json_str)
            
            self.logger.debug(f"Written JSON: {filepath}")
            
        except Exception as e:
            self.logger.error(f"Failed to write JSON {filepath}: {str(e)}")
            raise
    
    def read_json(self, filepath: str) -> Dict[str, Any]:
        """
        Read JSON data with automatic decompression detection
        
        Args:
            filepath: Input file path
            
        Returns:
            Parsed JSON data
        """
        try:
            if filepath.endswith('.gz'):
                with gzip.open(filepath, 'rt', encoding='utf-8') as f:
                    return json.load(f)
            else:
                with open(filepath, 'r', encoding='utf-8') as f:
                    return json.load(f)
                    
        except Exception as e:
            self.logger.error(f"Failed to read JSON {filepath}: {str(e)}")
            raise
    
    def copy_with_optimization(self, src: str, dst: str, optimize_size: bool = True) -> None:
        """
        Copy file with optional size optimization
        
        Args:
            src: Source file path
            dst: Destination file path
            optimize_size: Whether to optimize file size
        """
        try:
            if optimize_size and self._should_compress(src):
                # Compress certain file types
                with open(src, 'rb') as f_in:
                    with gzip.open(dst + '.gz', 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                self.logger.debug(f"Compressed copy: {src} -> {dst}.gz")
            else:
                shutil.copy2(src, dst)
                self.logger.debug(f"Standard copy: {src} -> {dst}")
                
        except Exception as e:
            self.logger.error(f"Failed to copy {src} to {dst}: {str(e)}")
            raise
    
    def create_temp_file(self, suffix: str = '', prefix: str = 'koda_vr_') -> str:
        """
        Create temporary file and track for cleanup
        
        Args:
            suffix: File suffix
            prefix: File prefix
            
        Returns:
            Path to temporary file
        """
        fd, temp_path = tempfile.mkstemp(suffix=suffix, prefix=prefix)
        os.close(fd)
        
        self._temp_files.append(temp_path)
        self.logger.debug(f"Created temp file: {temp_path}")
        
        return temp_path
    
    def cleanup_temp_files(self) -> None:
        """Clean up all tracked temporary files"""
        for temp_file in self._temp_files:
            try:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
                    self.logger.debug(f"Cleaned up temp file: {temp_file}")
            except Exception as e:
                self.logger.warning(f"Failed to cleanup {temp_file}: {str(e)}")
        
        self._temp_files.clear()
    
    def get_file_size_mb(self, filepath: str) -> float:
        """Get file size in megabytes"""
        try:
            return os.path.getsize(filepath) / (1024 * 1024)
        except OSError:
            return 0.0
    
    def ensure_directory_exists(self, directory: str) -> None:
        """Ensure directory exists, create if needed"""
        os.makedirs(directory, exist_ok=True)
    
    def _should_compress(self, filepath: str) -> bool:
        """Determine if file should be compressed based on type and size"""
        # Don't compress already compressed formats
        compressed_extensions = {'.jpg', '.jpeg', '.png', '.zip', '.gz', '.7z'}
        ext = Path(filepath).suffix.lower()
        
        if ext in compressed_extensions:
            return False
        
        # Compress text files and large binary files
        text_extensions = {'.json', '.xml', '.txt', '.csv', '.obj', '.mtl'}
        if ext in text_extensions:
            return True
        
        # Compress files larger than 1MB
        try:
            return self.get_file_size_mb(filepath) > 1.0
        except:
            return False


class AssetOrganizer:
    """Organize exported assets for optimal VR loading"""
    
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.logger = get_logger(__name__)
    
    def organize_by_distance(self, assets: List[Dict], camera_position: tuple) -> Dict[str, List[Dict]]:
        """
        Organize assets by distance from camera for LOD streaming
        
        Args:
            assets: List of asset dictionaries with position data
            camera_position: Camera/player position (x, y, z)
            
        Returns:
            Dictionary with distance-based asset groups
        """
        import math
        
        distance_groups = {
            'near': [],    # 0-10 units
            'medium': [],  # 10-50 units
            'far': [],     # 50+ units
        }
        
        for asset in assets:
            if 'position' not in asset:
                distance_groups['medium'].append(asset)
                continue
            
            # Calculate distance
            pos = asset['position']
            distance = math.sqrt(
                (pos[0] - camera_position[0]) ** 2 +
                (pos[1] - camera_position[1]) ** 2 +
                (pos[2] - camera_position[2]) ** 2
            )
            
            if distance <= 10:
                distance_groups['near'].append(asset)
            elif distance <= 50:
                distance_groups['medium'].append(asset)
            else:
                distance_groups['far'].append(asset)
        
        self.logger.info(f"Organized {len(assets)} assets by distance")
        return distance_groups
    
    def create_streaming_manifest(self, asset_groups: Dict, output_path: str) -> None:
        """
        Create manifest for progressive asset loading
        
        Args:
            asset_groups: Distance-organized asset groups
            output_path: Output path for manifest
        """
        manifest = {
            'streaming_strategy': 'distance_based',
            'load_order': ['near', 'medium', 'far'],
            'asset_groups': {},
            'total_assets': sum(len(group) for group in asset_groups.values())
        }
        
        for group_name, assets in asset_groups.items():
            manifest['asset_groups'][group_name] = {
                'count': len(assets),
                'estimated_memory_mb': sum(asset.get('memory_mb', 1.0) for asset in assets),
                'assets': assets
            }
        
        file_manager = FileManager()
        file_manager.write_json(output_path, manifest)
        
        self.logger.info(f"Created streaming manifest: {output_path}")


# Global instances
file_manager = FileManager()

def write_json(filepath: str, data: Dict[str, Any], compressed: bool = False) -> None:
    """Convenience function for JSON writing"""
    file_manager.write_json(filepath, data, compressed)

def read_json(filepath: str) -> Dict[str, Any]:
    """Convenience function for JSON reading"""
    return file_manager.read_json(filepath)