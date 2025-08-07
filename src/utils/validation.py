"""
Advanced scene validation for VR export
Tesla-grade validation with detailed performance analysis
"""

import bpy
import bmesh
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
from ..core.logging_manager import get_logger


@dataclass
class ValidationResult:
    """Comprehensive validation result with actionable insights"""
    is_valid: bool
    error_message: str
    warnings: List[str]
    performance_score: float  # 0-100 VR performance score
    polygon_count: int
    texture_memory_mb: float
    draw_calls: int
    optimization_suggestions: List[str]
    critical_issues: List[str]


@dataclass
class MeshAnalysis:
    """Detailed mesh analysis for VR optimization"""
    vertex_count: int
    polygon_count: int
    triangulated_count: int
    has_ngons: bool
    has_loose_vertices: bool
    has_duplicate_vertices: bool
    uv_islands: int
    texture_resolution: Tuple[int, int]
    material_count: int
    bounding_box_volume: float
    mesh_complexity_score: float


class VRSceneValidator:
    """Advanced VR scene validation with performance optimization insights"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # VR Performance Thresholds (based on industry research)
        self.MOBILE_VR_LIMITS = {
            'max_polygons': 100000,
            'max_texture_memory_mb': 256,
            'max_draw_calls': 50,
            'max_materials_per_object': 4,
            'max_texture_size': 2048
        }
        
        self.DESKTOP_VR_LIMITS = {
            'max_polygons': 500000,
            'max_texture_memory_mb': 1024,
            'max_draw_calls': 200,
            'max_materials_per_object': 8,
            'max_texture_size': 4096
        }
    
    def validate_scene_for_vr(self, context, target_platform: str = 'QUEST') -> ValidationResult:
        """
        Comprehensive VR scene validation with performance analysis
        
        Args:
            context: Blender context
            target_platform: Target VR platform for optimization limits
            
        Returns:
            ValidationResult with detailed analysis and suggestions
        """
        self.logger.info(f"Starting VR validation for platform: {target_platform}")
        
        # Select appropriate limits based on platform
        limits = self._get_platform_limits(target_platform)
        
        warnings = []
        critical_issues = []
        optimization_suggestions = []
        
        # Analyze all mesh objects in scene
        mesh_objects = [obj for obj in context.scene.objects if obj.type == 'MESH']
        
        if not mesh_objects:
            return ValidationResult(
                is_valid=False,
                error_message="No mesh objects found in scene",
                warnings=[],
                performance_score=0.0,
                polygon_count=0,
                texture_memory_mb=0.0,
                draw_calls=0,
                optimization_suggestions=["Add 3D objects to the scene"],
                critical_issues=["Empty scene"]
            )
        
        # Perform comprehensive analysis
        scene_analysis = self._analyze_scene_performance(mesh_objects, limits)
        
        # Check critical VR requirements
        if scene_analysis['total_polygons'] > limits['max_polygons']:
            critical_issues.append(
                f"Polygon count ({scene_analysis['total_polygons']:,}) exceeds "
                f"{target_platform} limit ({limits['max_polygons']:,})"
            )
        
        if scene_analysis['texture_memory_mb'] > limits['max_texture_memory_mb']:
            critical_issues.append(
                f"Texture memory ({scene_analysis['texture_memory_mb']:.1f}MB) exceeds "
                f"{target_platform} limit ({limits['max_texture_memory_mb']}MB)"
            )
        
        if scene_analysis['draw_calls'] > limits['max_draw_calls']:
            critical_issues.append(
                f"Draw calls ({scene_analysis['draw_calls']}) exceed "
                f"{target_platform} limit ({limits['max_draw_calls']})"
            )
        
        # Generate optimization suggestions
        optimization_suggestions.extend(self._generate_optimization_suggestions(scene_analysis, limits))
        
        # Check for common VR issues
        warnings.extend(self._check_vr_compatibility_issues(mesh_objects))
        
        # Calculate performance score
        performance_score = self._calculate_performance_score(scene_analysis, limits)
        
        is_valid = len(critical_issues) == 0
        error_message = "; ".join(critical_issues) if critical_issues else ""
        
        self.logger.info(f"Validation complete. Performance score: {performance_score:.1f}/100")
        
        return ValidationResult(
            is_valid=is_valid,
            error_message=error_message,
            warnings=warnings,
            performance_score=performance_score,
            polygon_count=scene_analysis['total_polygons'],
            texture_memory_mb=scene_analysis['texture_memory_mb'],
            draw_calls=scene_analysis['draw_calls'],
            optimization_suggestions=optimization_suggestions,
            critical_issues=critical_issues
        )
    
    def analyze_mesh_for_vr(self, obj) -> MeshAnalysis:
        """
        Deep analysis of individual mesh for VR optimization
        
        Args:
            obj: Blender mesh object
            
        Returns:
            MeshAnalysis with detailed mesh metrics
        """
        if obj.type != 'MESH' or not obj.data:
            raise ValueError("Object must be a mesh with valid data")
        
        mesh = obj.data
        
        # Create bmesh for advanced analysis
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.faces.ensure_lookup_table()
        bm.verts.ensure_lookup_table()
        
        try:
            # Basic mesh metrics
            vertex_count = len(bm.verts)
            polygon_count = len(bm.faces)
            
            # Triangulate to get triangle count
            bmesh.ops.triangulate(bm, faces=bm.faces)
            triangulated_count = len(bm.faces)
            
            # Check for problematic geometry
            has_ngons = any(len(face.verts) > 4 for face in mesh.polygons)
            has_loose_vertices = len([v for v in bm.verts if not v.link_faces]) > 0
            
            # Check for duplicate vertices
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)
            has_duplicate_vertices = len(bm.verts) < vertex_count
            
            # UV analysis
            uv_islands = self._count_uv_islands(mesh) if mesh.uv_layers else 0
            
            # Texture analysis
            texture_resolution = self._get_max_texture_resolution(obj)
            
            # Material analysis
            material_count = len(obj.material_slots)
            
            # Bounding box volume
            bbox_corners = [obj.matrix_world @ np.array(corner) for corner in obj.bound_box]
            bbox_volume = self._calculate_bbox_volume(bbox_corners)
            
            # Complexity score (0-100, higher = more complex)
            mesh_complexity_score = min(100.0, (
                (polygon_count / 10000) * 40 +  # Polygon complexity
                (material_count / 5) * 20 +     # Material complexity
                (texture_resolution[0] / 2048) * 20 +  # Texture complexity
                (20 if has_ngons or has_loose_vertices else 0)  # Geometry issues
            ))
            
            return MeshAnalysis(
                vertex_count=vertex_count,
                polygon_count=polygon_count,
                triangulated_count=triangulated_count,
                has_ngons=has_ngons,
                has_loose_vertices=has_loose_vertices,
                has_duplicate_vertices=has_duplicate_vertices,
                uv_islands=uv_islands,
                texture_resolution=texture_resolution,
                material_count=material_count,
                bounding_box_volume=bbox_volume,
                mesh_complexity_score=mesh_complexity_score
            )
            
        finally:
            bm.free()
    
    def _get_platform_limits(self, platform: str) -> Dict:
        """Get performance limits for specific VR platform"""
        if platform in ['QUEST', 'PICO']:
            return self.MOBILE_VR_LIMITS
        else:
            return self.DESKTOP_VR_LIMITS
    
    def _analyze_scene_performance(self, mesh_objects: List, limits: Dict) -> Dict:
        """Analyze overall scene performance metrics"""
        total_polygons = 0
        total_vertices = 0
        texture_memory_mb = 0.0
        draw_calls = len(mesh_objects)  # Base assumption: 1 draw call per object
        material_slots = 0
        
        for obj in mesh_objects:
            if obj.data:
                total_polygons += len(obj.data.polygons)
                total_vertices += len(obj.data.vertices)
                material_slots += len(obj.material_slots)
                
                # Estimate texture memory
                for slot in obj.material_slots:
                    if slot.material:
                        texture_memory_mb += self._estimate_material_memory(slot.material)
        
        return {
            'total_polygons': total_polygons,
            'total_vertices': total_vertices,
            'texture_memory_mb': texture_memory_mb,
            'draw_calls': draw_calls,
            'material_slots': material_slots
        }
    
    def _generate_optimization_suggestions(self, analysis: Dict, limits: Dict) -> List[str]:
        """Generate actionable optimization suggestions"""
        suggestions = []
        
        if analysis['total_polygons'] > limits['max_polygons'] * 0.8:
            reduction_needed = (analysis['total_polygons'] - limits['max_polygons']) / analysis['total_polygons']
            suggestions.append(f"Reduce polygon count by {reduction_needed:.1%} using decimation or LOD")
        
        if analysis['texture_memory_mb'] > limits['max_texture_memory_mb'] * 0.8:
            suggestions.append("Compress textures or reduce texture resolution")
        
        if analysis['draw_calls'] > limits['max_draw_calls'] * 0.8:
            suggestions.append("Merge objects with same materials to reduce draw calls")
        
        if analysis['material_slots'] > analysis['draw_calls'] * 2:
            suggestions.append("Consolidate materials using texture atlasing")
        
        return suggestions
    
    def _check_vr_compatibility_issues(self, mesh_objects: List) -> List[str]:
        """Check for common VR compatibility issues"""
        warnings = []
        
        objects_with_ngons = 0
        objects_with_loose_verts = 0
        objects_without_uvs = 0
        
        for obj in mesh_objects:
            if not obj.data:
                continue
                
            # Check for n-gons
            if any(len(face.vertices) > 4 for face in obj.data.polygons):
                objects_with_ngons += 1
            
            # Check for UV maps
            if not obj.data.uv_layers:
                objects_without_uvs += 1
        
        if objects_with_ngons > 0:
            warnings.append(f"{objects_with_ngons} objects have n-gons (may cause rendering issues)")
        
        if objects_without_uvs > 0:
            warnings.append(f"{objects_without_uvs} objects missing UV maps (materials may not display)")
        
        return warnings
    
    def _calculate_performance_score(self, analysis: Dict, limits: Dict) -> float:
        """Calculate VR performance score (0-100)"""
        polygon_score = max(0, 100 - (analysis['total_polygons'] / limits['max_polygons']) * 100)
        texture_score = max(0, 100 - (analysis['texture_memory_mb'] / limits['max_texture_memory_mb']) * 100)
        drawcall_score = max(0, 100 - (analysis['draw_calls'] / limits['max_draw_calls']) * 100)
        
        # Weighted average (polygons most important for VR)
        return (polygon_score * 0.5 + texture_score * 0.3 + drawcall_score * 0.2)
    
    def _count_uv_islands(self, mesh) -> int:
        """Count UV islands in mesh (simplified approximation)"""
        if not mesh.uv_layers:
            return 0
        return len(mesh.uv_layers[0].data) // 4  # Rough approximation
    
    def _get_max_texture_resolution(self, obj) -> Tuple[int, int]:
        """Get maximum texture resolution used by object"""
        max_res = (512, 512)  # Default
        
        for slot in obj.material_slots:
            if slot.material and slot.material.node_tree:
                for node in slot.material.node_tree.nodes:
                    if node.type == 'TEX_IMAGE' and node.image:
                        res = node.image.size
                        if res[0] * res[1] > max_res[0] * max_res[1]:
                            max_res = res
        
        return max_res
    
    def _estimate_material_memory(self, material) -> float:
        """Estimate texture memory usage for material (MB)"""
        memory_mb = 0.0
        
        if material.node_tree:
            for node in material.node_tree.nodes:
                if node.type == 'TEX_IMAGE' and node.image:
                    # Estimate: width * height * 4 bytes (RGBA) / (1024*1024)
                    w, h = node.image.size
                    memory_mb += (w * h * 4) / (1024 * 1024)
        
        return memory_mb
    
    def _calculate_bbox_volume(self, corners) -> float:
        """Calculate bounding box volume"""
        corners_array = np.array(corners)
        min_coords = np.min(corners_array, axis=0)
        max_coords = np.max(corners_array, axis=0)
        dimensions = max_coords - min_coords
        return float(np.prod(dimensions))


# Global validator instance
validator = VRSceneValidator()

def validate_scene_for_vr(context, target_platform: str = 'QUEST') -> ValidationResult:
    """Convenience function for scene validation"""
    return validator.validate_scene_for_vr(context, target_platform)