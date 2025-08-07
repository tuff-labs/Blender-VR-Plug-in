"""
Advanced VR Scene Processor
Tesla-grade scene analysis, optimization, and VR-specific processing
"""

import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime

from ..core.logging_manager import get_logger, LogContext
from ..utils.validation import ValidationResult, validate_scene_for_vr
from ..utils.mesh_utils import mesh_processor, MeshOptimizationResult
from ..utils.file_utils import file_manager


@dataclass
class SceneMetrics:
    """Comprehensive scene performance metrics"""
    total_vertices: int
    total_polygons: int
    total_materials: int
    total_textures: int
    estimated_memory_mb: float
    draw_calls: int
    performance_score: float
    bottlenecks: List[str]
    optimization_potential: float


@dataclass
class ProcessedObject:
    """VR-optimized object data"""
    name: str
    object_type: str
    vertices: List[Tuple[float, float, float]]
    polygons: List[Tuple[int, ...]]
    materials: List[str]
    uv_coordinates: List[Tuple[float, float]]
    transform_matrix: List[List[float]]
    bounding_box: Tuple[Vector, Vector]
    lod_levels: List[str] = field(default_factory=list)
    optimization_applied: List[str] = field(default_factory=list)
    vr_properties: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SceneData:
    """Complete processed scene data for VR export"""
    scene_name: str
    target_platform: str
    quality_preset: str
    processed_objects: List[ProcessedObject]
    scene_metrics: SceneMetrics
    materials: Dict[str, Any]
    lights: List[Dict[str, Any]]
    cameras: List[Dict[str, Any]]
    animations: List[Dict[str, Any]]
    export_settings: Dict[str, Any]
    processing_timestamp: datetime
    validation_result: ValidationResult


class VRSceneProcessor:
    """Revolutionary VR scene processing engine"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # Platform-specific optimization profiles
        self.PLATFORM_PROFILES = {
            'QUEST': {
                'max_polygons_per_object': 5000,
                'aggressive_decimation': True,
                'bake_lighting': True,
                'texture_compression': 'ASTC',
                'lod_distances': [5, 15, 30],
                'culling_distance': 50.0
            },
            'PICO': {
                'max_polygons_per_object': 5000,
                'aggressive_decimation': True,
                'bake_lighting': True,
                'texture_compression': 'ASTC',
                'lod_distances': [5, 15, 30],
                'culling_distance': 50.0
            },
            'STEAMVR': {
                'max_polygons_per_object': 25000,
                'aggressive_decimation': False,
                'bake_lighting': False,
                'texture_compression': 'BC7',
                'lod_distances': [10, 25, 50],
                'culling_distance': 100.0
            },
            'WEBXR': {
                'max_polygons_per_object': 8000,
                'aggressive_decimation': True,
                'bake_lighting': True,
                'texture_compression': 'WEBP',
                'lod_distances': [8, 20, 40],
                'culling_distance': 60.0
            },
            'UNITY': {
                'max_polygons_per_object': 15000,
                'aggressive_decimation': False,
                'bake_lighting': False,
                'texture_compression': 'DXT5',
                'lod_distances': [10, 30, 60],
                'culling_distance': 80.0
            },
            'UNREAL': {
                'max_polygons_per_object': 20000,
                'aggressive_decimation': False,
                'bake_lighting': False,
                'texture_compression': 'BC7',
                'lod_distances': [12, 35, 70],
                'culling_distance': 100.0
            }
        }
    
    def process_scene(self, context, target_platform: str, quality_preset: str) -> SceneData:
        """
        Process entire scene for VR export with advanced optimizations
        
        Args:
            context: Blender context
            target_platform: Target VR platform
            quality_preset: Quality/performance preset
            
        Returns:
            Complete processed scene data optimized for VR
        """
        scene_name = context.scene.name
        processing_start = datetime.now()
        
        with LogContext(self.logger, f"Processing scene '{scene_name}' for {target_platform}"):
            
            # Step 1: Validate scene for VR
            validation_result = validate_scene_for_vr(context, target_platform)
            if not validation_result.is_valid:
                self.logger.warning(f"Scene validation issues: {validation_result.error_message}")
            
            # Step 2: Get platform optimization profile
            profile = self.PLATFORM_PROFILES.get(target_platform, self.PLATFORM_PROFILES['QUEST'])
            
            # Step 3: Process all mesh objects
            processed_objects = self._process_mesh_objects(context, profile, quality_preset)
            
            # Step 4: Process materials and shaders
            materials = self._process_materials(context, profile)
            
            # Step 5: Process lighting (if needed)
            lights = self._process_lights(context, profile) if profile['bake_lighting'] else []
            
            # Step 6: Process cameras
            cameras = self._process_cameras(context)
            
            # Step 7: Process animations
            animations = self._process_animations(context)
            
            # Step 8: Calculate final scene metrics
            scene_metrics = self._calculate_scene_metrics(processed_objects, materials)
            
            # Step 9: Create export settings
            export_settings = self._create_export_settings(context, target_platform, quality_preset)
            
            scene_data = SceneData(
                scene_name=scene_name,
                target_platform=target_platform,
                quality_preset=quality_preset,
                processed_objects=processed_objects,
                scene_metrics=scene_metrics,
                materials=materials,
                lights=lights,
                cameras=cameras,
                animations=animations,
                export_settings=export_settings,
                processing_timestamp=processing_start,
                validation_result=validation_result
            )
            
            processing_time = (datetime.now() - processing_start).total_seconds()
            self.logger.info(f"Scene processing complete in {processing_time:.2f}s")
            self.logger.info(f"Final metrics: {scene_metrics.total_polygons:,} polygons, "
                           f"{scene_metrics.performance_score:.1f}/100 performance score")
            
            return scene_data
    
    def _process_mesh_objects(self, context, profile: Dict, quality_preset: str) -> List[ProcessedObject]:
        """Process all mesh objects with VR optimizations"""
        processed_objects = []
        mesh_objects = [obj for obj in context.scene.objects if obj.type == 'MESH' and obj.data]
        
        with LogContext(self.logger, f"Processing {len(mesh_objects)} mesh objects"):
            
            for obj in mesh_objects:
                try:
                    processed_obj = self._process_single_mesh(obj, profile, quality_preset)
                    processed_objects.append(processed_obj)
                except Exception as e:
                    self.logger.error(f"Failed to process object {obj.name}: {str(e)}")
                    continue
        
        return processed_objects
    
    def _process_single_mesh(self, obj, profile: Dict, quality_preset: str) -> ProcessedObject:
        """Process individual mesh object with advanced VR optimizations"""
        
        # Apply VR optimizations based on profile
        optimization_results = []
        
        # Check if object needs optimization
        polygon_count = len(obj.data.polygons)
        max_polygons = profile['max_polygons_per_object']
        
        if polygon_count > max_polygons or profile['aggressive_decimation']:
            # Apply mesh optimization
            mesh_result = mesh_processor.optimize_mesh_for_vr(obj, profile.get('platform', 'QUEST'))
            optimization_results.extend(mesh_result.optimizations_applied)
        
        # Generate LOD levels if specified
        lod_levels = []
        if profile.get('lod_distances'):
            try:
                lod_objects = mesh_processor.generate_lod_chain(obj)
                lod_levels = [lod_obj.name for lod_obj in lod_objects[1:]]  # Skip LOD0 (original)
            except Exception as e:
                self.logger.warning(f"LOD generation failed for {obj.name}: {str(e)}")
        
        # Extract mesh data
        mesh = obj.data
        
        # Get vertices in world space
        vertices = [(obj.matrix_world @ v.co)[:] for v in mesh.vertices]
        
        # Get polygon data
        polygons = [tuple(face.vertices) for face in mesh.polygons]
        
        # Get materials
        materials = [slot.material.name if slot.material else "Default" for slot in obj.material_slots]
        if not materials:
            materials = ["Default"]
        
        # Get UV coordinates
        uv_coordinates = []
        if mesh.uv_layers:
            uv_layer = mesh.uv_layers[0]
            for loop in mesh.loops:
                uv_coordinates.append(tuple(uv_layer.data[loop.index].uv))
        
        # Transform matrix
        transform_matrix = [list(row) for row in obj.matrix_world]
        
        # Bounding box
        bbox_corners = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
        bbox_min = Vector([min(corner[i] for corner in bbox_corners) for i in range(3)])
        bbox_max = Vector([max(corner[i] for corner in bbox_corners) for i in range(3)])
        
        # VR-specific properties
        vr_properties = {
            'culling_distance': profile['culling_distance'],
            'requires_lod': len(lod_levels) > 0,
            'optimization_level': quality_preset,
            'platform_specific': profile.get('platform_specific', {}),
            'estimated_memory_mb': self._estimate_object_memory(obj),
            'draw_calls': len(materials)  # Approximate
        }
        
        return ProcessedObject(
            name=obj.name,
            object_type='MESH',
            vertices=vertices,
            polygons=polygons,
            materials=materials,
            uv_coordinates=uv_coordinates,
            transform_matrix=transform_matrix,
            bounding_box=(bbox_min, bbox_max),
            lod_levels=lod_levels,
            optimization_applied=optimization_results,
            vr_properties=vr_properties
        )
    
    def _process_materials(self, context, profile: Dict) -> Dict[str, Any]:
        """Process and optimize materials for VR"""
        materials = {}
        
        for material in bpy.data.materials:
            if not material.users:
                continue
            
            material_data = {
                'name': material.name,
                'type': 'PBR' if material.use_nodes else 'BASIC',
                'properties': {},
                'textures': [],
                'optimization_applied': []
            }
            
            # Extract basic material properties
            if hasattr(material, 'diffuse_color'):
                material_data['properties']['base_color'] = list(material.diffuse_color)
            if hasattr(material, 'metallic'):
                material_data['properties']['metallic'] = material.metallic
            if hasattr(material, 'roughness'):
                material_data['properties']['roughness'] = material.roughness
            
            # Process node tree for PBR materials
            if material.use_nodes and material.node_tree:
                textures = self._extract_material_textures(material.node_tree, profile)
                material_data['textures'] = textures
            
            # Apply VR-specific material optimizations
            optimizations = self._optimize_material_for_vr(material_data, profile)
            material_data['optimization_applied'] = optimizations
            
            materials[material.name] = material_data
        
        return materials
    
    def _extract_material_textures(self, node_tree, profile: Dict) -> List[Dict]:
        """Extract texture information from material node tree"""
        textures = []
        
        for node in node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image:
                texture_data = {
                    'name': node.image.name,
                    'type': self._classify_texture_type(node),
                    'size': node.image.size[:],
                    'format': node.image.file_format,
                    'filepath': node.image.filepath,
                    'compression_target': profile.get('texture_compression', 'ASTC')
                }
                textures.append(texture_data)
        
        return textures
    
    def _classify_texture_type(self, node) -> str:
        """Classify texture type based on node connections"""
        # Simplified classification - full implementation would analyze node connections
        if 'normal' in node.name.lower() or 'bump' in node.name.lower():
            return 'NORMAL'
        elif 'rough' in node.name.lower():
            return 'ROUGHNESS'
        elif 'metal' in node.name.lower():
            return 'METALLIC'
        elif 'emiss' in node.name.lower():
            return 'EMISSION'
        else:
            return 'DIFFUSE'
    
    def _optimize_material_for_vr(self, material_data: Dict, profile: Dict) -> List[str]:
        """Apply VR-specific material optimizations"""
        optimizations = []
        
        # Texture size optimization
        for texture in material_data['textures']:
            max_size = 2048 if profile.get('aggressive_decimation') else 4096
            if texture['size'][0] > max_size or texture['size'][1] > max_size:
                optimizations.append(f"Texture {texture['name']} marked for resize to {max_size}px")
        
        # Material complexity reduction
        if len(material_data['textures']) > 4:
            optimizations.append("Complex material marked for texture atlas consolidation")
        
        return optimizations
    
    def _process_lights(self, context, profile: Dict) -> List[Dict[str, Any]]:
        """Process lighting for VR (typically baked for performance)"""
        lights = []
        
        for obj in context.scene.objects:
            if obj.type == 'LIGHT':
                light_data = {
                    'name': obj.name,
                    'type': obj.data.type,
                    'energy': obj.data.energy,
                    'color': list(obj.data.color),
                    'location': list(obj.location),
                    'rotation': list(obj.rotation_euler),
                    'bake_recommended': profile['bake_lighting']
                }
                lights.append(light_data)
        
        return lights
    
    def _process_cameras(self, context) -> List[Dict[str, Any]]:
        """Process camera objects"""
        cameras = []
        
        for obj in context.scene.objects:
            if obj.type == 'CAMERA':
                camera_data = {
                    'name': obj.name,
                    'location': list(obj.location),
                    'rotation': list(obj.rotation_euler),
                    'fov': obj.data.angle,
                    'clip_start': obj.data.clip_start,
                    'clip_end': obj.data.clip_end
                }
                cameras.append(camera_data)
        
        return cameras
    
    def _process_animations(self, context) -> List[Dict[str, Any]]:
        """Process animation data"""
        animations = []
        
        # Process action-based animations
        for action in bpy.data.actions:
            if action.users > 0:
                animation_data = {
                    'name': action.name,
                    'frame_range': (int(action.frame_range[0]), int(action.frame_range[1])),
                    'channel_count': len(action.fcurves),
                    'type': 'ACTION'
                }
                animations.append(animation_data)
        
        return animations
    
    def _calculate_scene_metrics(self, objects: List[ProcessedObject], materials: Dict) -> SceneMetrics:
        """Calculate comprehensive scene performance metrics"""
        total_vertices = sum(len(obj.vertices) for obj in objects)
        total_polygons = sum(len(obj.polygons) for obj in objects)
        total_materials = len(materials)
        
        # Count textures
        total_textures = sum(len(mat['textures']) for mat in materials.values())
        
        # Estimate memory usage
        estimated_memory_mb = sum(obj.vr_properties.get('estimated_memory_mb', 1.0) for obj in objects)
        
        # Calculate draw calls
        draw_calls = sum(obj.vr_properties.get('draw_calls', 1) for obj in objects)
        
        # Identify bottlenecks
        bottlenecks = []
        if total_polygons > 100000:
            bottlenecks.append("High polygon count")
        if estimated_memory_mb > 500:
            bottlenecks.append("High memory usage")
        if draw_calls > 100:
            bottlenecks.append("High draw call count")
        
        # Calculate performance score (0-100)
        polygon_score = max(0, 100 - (total_polygons / 200000) * 100)
        memory_score = max(0, 100 - (estimated_memory_mb / 1000) * 100)
        drawcall_score = max(0, 100 - (draw_calls / 200) * 100)
        performance_score = (polygon_score * 0.5 + memory_score * 0.3 + drawcall_score * 0.2)
        
        # Calculate optimization potential
        optimization_potential = max(0, 100 - performance_score)
        
        return SceneMetrics(
            total_vertices=total_vertices,
            total_polygons=total_polygons,
            total_materials=total_materials,
            total_textures=total_textures,
            estimated_memory_mb=estimated_memory_mb,
            draw_calls=draw_calls,
            performance_score=performance_score,
            bottlenecks=bottlenecks,
            optimization_potential=optimization_potential
        )
    
    def _create_export_settings(self, context, target_platform: str, quality_preset: str) -> Dict[str, Any]:
        """Create comprehensive export settings"""
        return {
            'blender_version': bpy.app.version_string,
            'scene_name': context.scene.name,
            'target_platform': target_platform,
            'quality_preset': quality_preset,
            'coordinate_system': 'right_handed_y_up',  # Blender default
            'units': context.scene.unit_settings.system,
            'scale_factor': context.scene.unit_settings.scale_length,
            'frame_rate': context.scene.render.fps,
            'vr_specific': {
                'ipd': 0.064,  # Standard interpupillary distance
                'comfort_settings': {
                    'max_velocity': 10.0,  # m/s
                    'smooth_locomotion': True,
                    'comfort_vignette': True
                }
            }
        }
    
    def _estimate_object_memory(self, obj) -> float:
        """Estimate memory usage for object in MB"""
        if not obj.data:
            return 0.0
        
        # Rough estimation: vertices + polygons + materials + textures
        vertex_memory = len(obj.data.vertices) * 0.0001  # ~100 bytes per vertex
        polygon_memory = len(obj.data.polygons) * 0.00005  # ~50 bytes per polygon
        
        # Texture memory estimation
        texture_memory = 0.0
        for slot in obj.material_slots:
            if slot.material and slot.material.node_tree:
                for node in slot.material.node_tree.nodes:
                    if node.type == 'TEX_IMAGE' and node.image:
                        w, h = node.image.size
                        texture_memory += (w * h * 4) / (1024 * 1024)  # 4 bytes per pixel (RGBA)
        
        return vertex_memory + polygon_memory + texture_memory


# Global processor instance
scene_processor = VRSceneProcessor()

def process_scene(context, target_platform: str, quality_preset: str) -> SceneData:
    """Convenience function for scene processing"""
    return scene_processor.process_scene(context, target_platform, quality_preset)