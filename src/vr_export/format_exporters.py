"""
VR-Optimized Format Exporters
Revolutionary export system with platform-specific optimizations
"""

import bpy
import os
import json
import time
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from ..core.logging_manager import get_logger, LogContext
from ..utils.file_utils import file_manager
from .scene_processor import SceneData
from .shader_converter import shader_converter


@dataclass
class ExportResult:
    """Export operation result with detailed information"""
    success: bool
    files_created: List[str]
    total_file_size_mb: float
    export_time_seconds: float
    error_message: str
    warnings: List[str]
    timestamp: datetime
    platform_manifest: Optional[str] = None


class BaseVRExporter(ABC):
    """Abstract base class for VR format exporters"""
    
    def __init__(self, format_name: str):
        self.format_name = format_name
        self.logger = get_logger(__name__)
    
    @abstractmethod
    def export(self, scene_data: SceneData, export_path: str, platform: str, settings: Any) -> ExportResult:
        """Export scene data to specific format"""
        pass
    
    @abstractmethod
    def get_file_extensions(self) -> List[str]:
        """Get supported file extensions for this exporter"""
        pass
    
    def _create_export_result(self, success: bool, files: List[str], 
                            export_time: float, error: str = "", 
                            warnings: List[str] = None) -> ExportResult:
        """Create standardized export result"""
        total_size = sum(
            os.path.getsize(f) / (1024 * 1024) 
            for f in files if os.path.exists(f)
        )
        
        return ExportResult(
            success=success,
            files_created=files,
            total_file_size_mb=total_size,
            export_time_seconds=export_time,
            error_message=error,
            warnings=warnings or [],
            timestamp=datetime.now()
        )


class GLTFVRExporter(BaseVRExporter):
    """GLTF 2.0 exporter optimized for VR platforms"""
    
    def __init__(self):
        super().__init__("GLTF")
        
        # VR-specific GLTF extensions
        self.VR_EXTENSIONS = {
            'KHR_draco_mesh_compression': True,  # Mesh compression
            'KHR_texture_transform': True,       # Texture optimization
            'KHR_materials_unlit': True,         # Mobile VR optimization
            'MSFT_lod': True,                    # Level of detail
            'KHR_lights_punctual': True,         # Lighting
        }
        
        # Platform-specific optimizations
        self.PLATFORM_SETTINGS = {
            'QUEST': {
                'draco_compression': 14,  # Maximum compression
                'texture_format': 'WEBP',
                'max_texture_size': 2048,
                'quantize_positions': 14,
                'quantize_normals': 10,
                'quantize_texcoords': 12
            },
            'WEBXR': {
                'draco_compression': 10,
                'texture_format': 'WEBP',
                'max_texture_size': 2048,
                'binary_format': False  # Separate .gltf + .bin for web
            },
            'STEAMVR': {
                'draco_compression': 6,   # Less aggressive
                'texture_format': 'PNG',
                'max_texture_size': 4096,
                'preserve_quality': True
            }
        }
    
    def export(self, scene_data: SceneData, export_path: str, platform: str, settings: Any) -> ExportResult:
        """Export scene as VR-optimized GLTF"""
        start_time = time.time()
        files_created = []
        warnings = []
        
        try:
            with LogContext(self.logger, f"Exporting GLTF for {platform}"):
                
                # Get platform-specific settings
                platform_config = self.PLATFORM_SETTINGS.get(platform, self.PLATFORM_SETTINGS['QUEST'])
                
                # Prepare export directory
                export_dir = file_manager.create_export_directory(export_path, platform)
                
                # Configure GLTF export settings
                gltf_settings = self._configure_gltf_settings(scene_data, platform_config)
                
                # Apply VR-specific optimizations
                self._apply_vr_optimizations(scene_data, platform_config)
                
                # Check if GLTF exporter is available
                if not hasattr(bpy.ops.export_scene, 'gltf'):
                    raise Exception("GLTF exporter not available. Enable glTF 2.0 add-on.")
                
                # Perform GLTF export
                gltf_path = os.path.join(export_dir, f"{scene_data.scene_name}.gltf")
                
                export_result = bpy.ops.export_scene.gltf(
                    filepath=gltf_path,
                    **gltf_settings
                )
                
                if export_result != {'FINISHED'}:
                    raise Exception("GLTF export failed")
                
                files_created.append(gltf_path)
                
                # Export additional VR-specific files
                additional_files = self._export_vr_specific_files(scene_data, export_dir, platform)
                files_created.extend(additional_files)
                
                # Generate VR manifest
                manifest_path = self._generate_vr_manifest(scene_data, export_dir, platform, files_created)
                if manifest_path:
                    files_created.append(manifest_path)
                
                export_time = time.time() - start_time
                self.logger.info(f"GLTF export completed in {export_time:.2f}s")
                
                return self._create_export_result(True, files_created, export_time, warnings=warnings)
                
        except Exception as e:
            export_time = time.time() - start_time
            self.logger.error(f"GLTF export failed: {str(e)}")
            return self._create_export_result(False, files_created, export_time, str(e), warnings)
    
    def get_file_extensions(self) -> List[str]:
        return ['.gltf', '.glb', '.bin']
    
    def _configure_gltf_settings(self, scene_data: SceneData, platform_config: Dict) -> Dict:
        """Configure GLTF export settings for VR"""
        settings = {
            # Basic settings
            'use_selection': False,
            'export_format': 'GLB' if platform_config.get('binary_format', True) else 'GLTF_SEPARATE',
            
            # Geometry settings
            'export_apply': True,
            'export_yup': True,  # VR standard coordinate system
            
            # Material settings
            'export_materials': 'EXPORT',
            'export_colors': True,
            'export_image_format': 'AUTO',
            
            # Animation settings
            'export_animations': scene_data.export_settings.get('export_animations', True),
            'export_frame_range': True,
            'export_frame_step': 1,
            'export_force_sampling': False,
            
            # VR-specific optimizations
            'export_draco_mesh_compression_enable': True,
            'export_draco_mesh_compression_level': platform_config.get('draco_compression', 6),
            'export_draco_position_quantization': platform_config.get('quantize_positions', 14),
            'export_draco_normal_quantization': platform_config.get('quantize_normals', 10),
            'export_draco_texcoord_quantization': platform_config.get('quantize_texcoords', 12),
            
            # Texture settings
            'export_texture_dir': '',
            'export_jpeg_quality': 90,
            
            # Lighting
            'export_lights': scene_data.export_settings.get('export_lights', False),
            
            # Extensions
            'export_extras': True,
            'export_cameras': False,  # VR doesn't typically use scene cameras
            
            # Performance
            'export_unused_images': False,
            'export_unused_textures': False,
        }
        
        return settings
    
    def _apply_vr_optimizations(self, scene_data: SceneData, platform_config: Dict):
        """Apply VR-specific optimizations before export"""
        
        # Texture optimization
        max_texture_size = platform_config.get('max_texture_size', 2048)
        
        for material_data in scene_data.materials.values():
            for texture in material_data.get('textures', []):
                original_size = texture.get('size', [1024, 1024])
                if max(original_size) > max_texture_size:
                    # Mark for resizing (actual resizing would be done by the export process)
                    texture['target_size'] = [
                        min(original_size[0], max_texture_size),
                        min(original_size[1], max_texture_size)
                    ]
        
        # LOD optimization
        if platform_config.get('generate_lods', False):
            # Configure LOD generation
            pass
    
    def _export_vr_specific_files(self, scene_data: SceneData, export_dir: str, platform: str) -> List[str]:
        """Export additional VR-specific files"""
        additional_files = []
        
        # Export shader definitions
        shader_path = os.path.join(export_dir, 'vr_shaders.json')
        shader_definitions = self._generate_shader_definitions(scene_data, platform)
        file_manager.write_json(shader_path, shader_definitions)
        additional_files.append(shader_path)
        
        # Export VR comfort settings
        comfort_path = os.path.join(export_dir, 'vr_comfort.json')
        comfort_settings = self._generate_comfort_settings(scene_data, platform)
        file_manager.write_json(comfort_path, comfort_settings)
        additional_files.append(comfort_path)
        
        # Export performance hints
        performance_path = os.path.join(export_dir, 'vr_performance.json')
        performance_hints = self._generate_performance_hints(scene_data, platform)
        file_manager.write_json(performance_path, performance_hints)
        additional_files.append(performance_path)
        
        return additional_files
    
    def _generate_shader_definitions(self, scene_data: SceneData, platform: str) -> Dict:
        """Generate VR-optimized shader definitions"""
        shader_definitions = {
            'platform': platform,
            'shaders': {},
            'materials': {}
        }
        
        # Convert materials to VR-optimized shaders
        for material_name, material_data in scene_data.materials.items():
            # Create a mock Blender material for conversion
            if material_name in bpy.data.materials:
                blender_material = bpy.data.materials[material_name]
                converted_material = shader_converter.convert_material_for_vr(blender_material, platform)
                
                shader_definitions['materials'][material_name] = {
                    'type': converted_material.material_type,
                    'properties': [prop.__dict__ for prop in converted_material.properties],
                    'textures': converted_material.textures,
                    'alpha_mode': converted_material.alpha_mode,
                    'double_sided': converted_material.double_sided
                }
        
        return shader_definitions
    
    def _generate_comfort_settings(self, scene_data: SceneData, platform: str) -> Dict:
        """Generate VR comfort and safety settings"""
        return {
            'platform': platform,
            'comfort_settings': {
                'locomotion': {
                    'max_speed': 10.0,  # m/s
                    'acceleration_limit': 5.0,
                    'snap_turning': True,
                    'smooth_turning_speed': 90.0,  # degrees/second
                    'teleport_enabled': True
                },
                'visual_comfort': {
                    'vignette_enabled': True,
                    'fade_on_movement': True,
                    'static_reference_objects': [],
                    'comfort_mode_available': True
                },
                'safety': {
                    'guardian_system': platform in ['QUEST', 'PICO'],
                    'play_area_warning': True,
                    'emergency_exit': True,
                    'session_time_warning': 30  # minutes
                }
            }
        }
    
    def _generate_performance_hints(self, scene_data: SceneData, platform: str) -> Dict:
        """Generate performance optimization hints"""
        return {
            'platform': platform,
            'performance_profile': {
                'target_framerate': 90 if platform in ['STEAMVR'] else 72,
                'render_scale': 1.0,
                'msaa_level': 4 if platform in ['QUEST', 'PICO'] else 8,
                'foveated_rendering': platform in ['QUEST', 'PICO'],
                'dynamic_resolution': True
            },
            'optimization_hints': {
                'total_polygons': scene_data.scene_metrics.total_polygons,
                'draw_calls': scene_data.scene_metrics.draw_calls,
                'texture_memory_mb': scene_data.scene_metrics.estimated_memory_mb,
                'performance_score': scene_data.scene_metrics.performance_score,
                'bottlenecks': scene_data.scene_metrics.bottlenecks,
                'optimization_suggestions': [
                    f"Consider LOD system for {len(scene_data.processed_objects)} objects",
                    f"Texture memory usage: {scene_data.scene_metrics.estimated_memory_mb:.1f}MB",
                    f"Draw calls: {scene_data.scene_metrics.draw_calls}"
                ]
            }
        }
    
    def _generate_vr_manifest(self, scene_data: SceneData, export_dir: str, platform: str, files: List[str]) -> Optional[str]:
        """Generate VR platform manifest"""
        manifest_data = {
            'format': 'GLTF_VR',
            'version': '1.0',
            'platform': platform,
            'scene_name': scene_data.scene_name,
            'export_timestamp': scene_data.processing_timestamp.isoformat(),
            'files': {
                'main_scene': [f for f in files if f.endswith(('.gltf', '.glb'))],
                'shaders': [f for f in files if 'shader' in f],
                'configs': [f for f in files if f.endswith('.json')]
            },
            'scene_statistics': {
                'objects': len(scene_data.processed_objects),
                'materials': len(scene_data.materials),
                'polygons': scene_data.scene_metrics.total_polygons,
                'performance_score': scene_data.scene_metrics.performance_score
            },
            'vr_features': {
                'supports_streaming': True,
                'supports_lod': any(obj.lod_levels for obj in scene_data.processed_objects),
                'comfort_features': True,
                'platform_optimized': True
            }
        }
        
        manifest_path = os.path.join(export_dir, f'{platform.lower()}_manifest.json')
        file_manager.write_json(manifest_path, manifest_data)
        
        return manifest_path


class FBXVRExporter(BaseVRExporter):
    """FBX exporter optimized for VR game engines"""
    
    def __init__(self):
        super().__init__("FBX")
    
    def export(self, scene_data: SceneData, export_path: str, platform: str, settings: Any) -> ExportResult:
        """Export scene as VR-optimized FBX"""
        start_time = time.time()
        files_created = []
        warnings = []
        
        try:
            with LogContext(self.logger, f"Exporting FBX for {platform}"):
                
                # Check FBX exporter availability
                if not hasattr(bpy.ops.export_scene, 'fbx'):
                    raise Exception("FBX exporter not available. Enable FBX add-on.")
                
                # Prepare export directory
                export_dir = file_manager.create_export_directory(export_path, platform)
                
                # Configure FBX settings for VR
                fbx_settings = self._configure_fbx_settings(scene_data, platform)
                
                # Export FBX
                fbx_path = os.path.join(export_dir, f"{scene_data.scene_name}.fbx")
                
                export_result = bpy.ops.export_scene.fbx(
                    filepath=fbx_path,
                    **fbx_settings
                )
                
                if export_result != {'FINISHED'}:
                    raise Exception("FBX export failed")
                
                files_created.append(fbx_path)
                
                # Export additional files for Unity/Unreal
                if platform in ['UNITY', 'UNREAL']:
                    additional_files = self._export_engine_specific_files(scene_data, export_dir, platform)
                    files_created.extend(additional_files)
                
                export_time = time.time() - start_time
                return self._create_export_result(True, files_created, export_time, warnings=warnings)
                
        except Exception as e:
            export_time = time.time() - start_time
            return self._create_export_result(False, files_created, export_time, str(e), warnings)
    
    def get_file_extensions(self) -> List[str]:
        return ['.fbx']
    
    def _configure_fbx_settings(self, scene_data: SceneData, platform: str) -> Dict:
        """Configure FBX export settings for VR platforms"""
        base_settings = {
            'use_selection': False,
            'global_scale': 1.0,
            'apply_unit_scale': True,
            'use_mesh_modifiers': True,
            'mesh_smooth_type': 'OFF',  # VR prefers explicit normals
            'use_armature_deform_only': True,
            'add_leaf_bones': False,
            'use_anim': scene_data.export_settings.get('export_animations', True),
            'path_mode': 'COPY',
            'embed_textures': False,  # Keep textures separate for optimization
        }
        
        # Platform-specific adjustments
        if platform == 'UNITY':
            base_settings.update({
                'axis_forward': '-Z',
                'axis_up': 'Y',
                'apply_scale_options': 'FBX_SCALE_UNITS',
            })
        elif platform == 'UNREAL':
            base_settings.update({
                'axis_forward': '-Y',
                'axis_up': 'Z',
                'apply_scale_options': 'FBX_SCALE_UNITS',
                'add_leaf_bones': True,  # Unreal prefers leaf bones
            })
        
        return base_settings
    
    def _export_engine_specific_files(self, scene_data: SceneData, export_dir: str, platform: str) -> List[str]:
        """Export engine-specific configuration files"""
        additional_files = []
        
        if platform == 'UNITY':
            # Unity import settings
            unity_settings = {
                'import_settings': {
                    'scale_factor': 1.0,
                    'convert_units': True,
                    'import_materials': True,
                    'import_animations': True,
                    'generate_colliders': False,
                    'optimize_mesh': True
                },
                'vr_settings': {
                    'optimize_for_vr': True,
                    'use_gpu_instancing': True,
                    'batch_static_objects': True
                }
            }
            
            unity_path = os.path.join(export_dir, 'unity_import_settings.json')
            file_manager.write_json(unity_path, unity_settings)
            additional_files.append(unity_path)
            
        elif platform == 'UNREAL':
            # Unreal import settings
            unreal_settings = {
                'import_settings': {
                    'scale_factor': 1.0,
                    'convert_units': True,
                    'import_materials': True,
                    'import_animations': True,
                    'generate_lightmap_uvs': True,
                    'combine_meshes': False
                },
                'vr_settings': {
                    'forward_rendering': True,
                    'instanced_stereo': True,
                    'mobile_multi_view': platform in ['QUEST', 'PICO']
                }
            }
            
            unreal_path = os.path.join(export_dir, 'unreal_import_settings.json')
            file_manager.write_json(unreal_path, unreal_settings)
            additional_files.append(unreal_path)
        
        return additional_files


class USDVRExporter(BaseVRExporter):
    """USD exporter for advanced VR pipelines"""
    
    def __init__(self):
        super().__init__("USD")
    
    def export(self, scene_data: SceneData, export_path: str, platform: str, settings: Any) -> ExportResult:
        """Export scene as VR-optimized USD"""
        start_time = time.time()
        
        try:
            with LogContext(self.logger, f"Exporting USD for {platform}"):
                
                # Check USD exporter availability
                if not hasattr(bpy.ops.wm, 'usd_export'):
                    raise Exception("USD exporter not available. Enable USD add-on.")
                
                # USD export implementation would go here
                # This is a placeholder for now
                export_time = time.time() - start_time
                return self._create_export_result(
                    False, [], export_time, 
                    "USD export not fully implemented yet"
                )
                
        except Exception as e:
            export_time = time.time() - start_time
            return self._create_export_result(False, [], export_time, str(e))
    
    def get_file_extensions(self) -> List[str]:
        return ['.usd', '.usda', '.usdc']


class VRExporterFactory:
    """Factory for creating VR format exporters"""
    
    _exporters = {
        'GLTF': GLTFVRExporter,
        'FBX': FBXVRExporter,
        'USD': USDVRExporter,
    }
    
    @classmethod
    def get_exporter(cls, format_name: str) -> BaseVRExporter:
        """Get exporter instance for specified format"""
        exporter_class = cls._exporters.get(format_name.upper())
        if not exporter_class:
            raise ValueError(f"Unsupported export format: {format_name}")
        
        return exporter_class()
    
    @classmethod
    def get_supported_formats(cls) -> List[str]:
        """Get list of supported export formats"""
        return list(cls._exporters.keys())


# Global factory instance
format_exporters = VRExporterFactory()

def get_exporter(format_name: str) -> BaseVRExporter:
    """Convenience function to get exporter"""
    return format_exporters.get_exporter(format_name)