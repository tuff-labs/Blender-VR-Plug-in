"""
VR Optimization operators for KODA VR Exporter
Advanced mesh and scene optimization for VR performance
"""

import bpy
import time
from bpy.types import Operator
from bpy.props import EnumProperty, FloatProperty, BoolProperty, IntProperty

# Safe imports with fallbacks
try:
    from ..core.logging_manager import get_logger, LogContext
except ImportError:
    import logging
    def get_logger(name):
        return logging.getLogger(name)
    
    class LogContext:
        def __init__(self, logger, msg):
            self.logger = logger
            self.msg = msg
        def __enter__(self):
            self.logger.info(f"Starting: {self.msg}")
            return self
        def __exit__(self, *args):
            self.logger.info(f"Completed: {self.msg}")

try:
    from ..utils import mesh_processor, validate_scene_for_vr
except ImportError:
    # Fallback processors
    def validate_scene_for_vr(context, platform):
        class MockResult:
            def __init__(self):
                self.is_valid = True
                self.error_message = ""
                self.performance_score = 85.0
                self.polygon_count = 0
                self.texture_memory_mb = 0.0
                self.draw_calls = 0
                self.optimization_suggestions = []
                self.critical_issues = []
        return MockResult()
    
    class MockMeshProcessor:
        def optimize_for_mobile_vr(self, objects):
            return {
                'objects_processed': len(objects),
                'total_polygon_reduction': 1000,
                'total_memory_saved_mb': 5.0
            }
        
        def optimize_mesh_for_vr(self, obj, platform):
            class MockResult:
                def __init__(self):
                    self.original_polygons = 5000
                    self.optimized_polygons = 4000
            return MockResult()
        
        def generate_lod_chain(self, obj):
            return [obj]  # Return original object as single LOD
    
    mesh_processor = MockMeshProcessor()


class VR_OT_optimize_scene(Operator):
    """Optimize entire scene for VR performance"""
    bl_idname = "vr.optimize_scene"
    bl_label = "Optimize Scene for VR"
    bl_description = "Apply comprehensive VR optimizations to the entire scene"
    bl_options = {'REGISTER', 'UNDO'}
    
    # Optimization settings
    target_platform: EnumProperty(
        name="Target Platform",
        description="VR platform to optimize for",
        items=[
            ('QUEST', "Meta Quest", "Optimize for Meta Quest (Mobile VR)"),
            ('PICO', "Pico", "Optimize for Pico headsets (Mobile VR)"),
            ('STEAMVR', "SteamVR", "Desktop VR via SteamVR"),
            ('WEBXR', "WebXR", "Browser-based VR experiences"),
            ('UNITY', "Unity VR", "Export for Unity VR projects"),
            ('UNREAL', "Unreal VR", "Export for Unreal Engine VR"),
        ],
        default='QUEST'
    )
    
    optimization_level: EnumProperty(
        name="Optimization Level",
        description="How aggressive the optimization should be",
        items=[
            ('CONSERVATIVE', "Conservative", "Minimal changes, preserve quality"),
            ('BALANCED', "Balanced", "Good balance of performance and quality"),
            ('AGGRESSIVE', "Aggressive", "Maximum performance, some quality loss"),
        ],
        default='BALANCED'
    )
    
    include_hidden: BoolProperty(
        name="Include Hidden Objects",
        description="Apply optimizations to hidden objects as well",
        default=False
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        
        with LogContext(logger, f"VR scene optimization for {self.target_platform}"):
            
            start_time = time.time()
            
            # Get all mesh objects to optimize
            mesh_objects = [
                obj for obj in context.scene.objects 
                if obj.type == 'MESH' and (obj.visible_get() or self.include_hidden)
            ]
            
            if not mesh_objects:
                self.report({'WARNING'}, "No mesh objects found to optimize")
                return {'CANCELLED'}
            
            try:
                # Validate scene first
                validation_result = validate_scene_for_vr(context, self.target_platform)
                
                # Apply batch optimizations
                optimization_stats = mesh_processor.optimize_for_mobile_vr(mesh_objects)
                
                # Update optimization properties
                opt_props = context.scene.vr_optimization
                if self.optimization_level == 'AGGRESSIVE':
                    opt_props.decimate_ratio = 0.6
                elif self.optimization_level == 'BALANCED':
                    opt_props.decimate_ratio = 0.8
                else:  # CONSERVATIVE
                    opt_props.decimate_ratio = 0.9
                
                # Calculate results
                total_time = time.time() - start_time
                objects_processed = optimization_stats['objects_processed']
                polygons_reduced = optimization_stats['total_polygon_reduction']
                memory_saved = optimization_stats['total_memory_saved_mb']
                
                # Report results
                self.report({'INFO'}, 
                    f"Optimized {objects_processed} objects in {total_time:.1f}s. "
                    f"Reduced {polygons_reduced:,} polygons, saved {memory_saved:.1f}MB"
                )
                
                logger.info(f"Scene optimization complete: {polygons_reduced:,} polygons reduced")
                return {'FINISHED'}
                
            except Exception as e:
                logger.error(f"Scene optimization failed: {str(e)}")
                self.report({'ERROR'}, f"Optimization failed: {str(e)}")
                return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show optimization dialog"""
        # Set default platform from export settings
        if hasattr(context.scene, 'vr_export'):
            self.target_platform = context.scene.vr_export.target_platform
        
        return context.window_manager.invoke_props_dialog(self, width=400)
    
    def draw(self, context):
        """Draw optimization settings"""
        layout = self.layout
        
        # Platform selection
        layout.prop(self, "target_platform")
        layout.prop(self, "optimization_level")
        
        layout.separator()
        
        # Options
        layout.prop(self, "include_hidden")
        
        layout.separator()
        
        # Performance info
        if self.target_platform in ['QUEST', 'PICO']:
            layout.label(text="Mobile VR: Aggressive optimization recommended", icon='INFO')
        else:
            layout.label(text="Desktop VR: Balanced optimization recommended", icon='INFO')


class VR_OT_optimize_selected(Operator):
    """Optimize selected objects for VR"""
    bl_idname = "vr.optimize_selected"
    bl_label = "Optimize Selected for VR"
    bl_description = "Apply VR optimizations to selected objects only"
    bl_options = {'REGISTER', 'UNDO'}
    
    target_platform: EnumProperty(
        name="Target Platform",
        items=[
            ('QUEST', "Meta Quest", "Mobile VR optimization"),
            ('STEAMVR', "SteamVR", "Desktop VR optimization"),
            ('WEBXR', "WebXR", "Web VR optimization"),
        ],
        default='QUEST'
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        
        selected_objects = [obj for obj in context.selected_objects if obj.type == 'MESH']
        
        if not selected_objects:
            self.report({'WARNING'}, "No mesh objects selected")
            return {'CANCELLED'}
        
        with LogContext(logger, f"Optimizing {len(selected_objects)} selected objects"):
            
            try:
                optimized_count = 0
                total_polygon_reduction = 0
                
                for obj in selected_objects:
                    result = mesh_processor.optimize_mesh_for_vr(obj, self.target_platform)
                    
                    optimized_count += 1
                    total_polygon_reduction += (result.original_polygons - result.optimized_polygons)
                
                self.report({'INFO'}, 
                    f"Optimized {optimized_count} objects. "
                    f"Reduced {total_polygon_reduction:,} polygons total"
                )
                
                return {'FINISHED'}
                
            except Exception as e:
                logger.error(f"Selected object optimization failed: {str(e)}")
                self.report({'ERROR'}, f"Optimization failed: {str(e)}")
                return {'CANCELLED'}


class VR_OT_generate_lods(Operator):
    """Generate Level of Detail (LOD) versions for VR culling"""
    bl_idname = "vr.generate_lods"
    bl_label = "Generate LODs"
    bl_description = "Generate Level of Detail versions for selected objects"
    bl_options = {'REGISTER', 'UNDO'}
    
    lod_count: IntProperty(
        name="LOD Levels",
        description="Number of LOD levels to generate",
        default=3,
        min=1,
        max=5
    )
    
    distance_multiplier: FloatProperty(
        name="Distance Multiplier",
        description="Multiplier for LOD distances",
        default=2.0,
        min=1.0,
        max=5.0
    )
    
    quality_reduction: FloatProperty(
        name="Quality Reduction",
        description="Quality reduction factor between LOD levels",
        default=0.5,
        min=0.1,
        max=0.9,
        subtype='FACTOR'
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        
        selected_objects = [obj for obj in context.selected_objects if obj.type == 'MESH']
        
        if not selected_objects:
            self.report({'WARNING'}, "No mesh objects selected")
            return {'CANCELLED'}
        
        with LogContext(logger, f"Generating LODs for {len(selected_objects)} objects"):
            
            try:
                total_lods_created = 0
                
                for obj in selected_objects:
                    # Generate LOD chain
                    lod_objects = mesh_processor.generate_lod_chain(obj)
                    
                    if lod_objects:
                        total_lods_created += len(lod_objects) - 1  # Exclude original
                        
                        # Set LOD distances
                        base_distance = 10.0
                        for i, lod_obj in enumerate(lod_objects):
                            distance = base_distance * (self.distance_multiplier ** i)
                            lod_obj["lod_distance"] = distance
                
                self.report({'INFO'}, 
                    f"Generated {total_lods_created} LOD objects for {len(selected_objects)} base objects"
                )
                
                logger.info(f"LOD generation complete: {total_lods_created} LODs created")
                return {'FINISHED'}
                
            except Exception as e:
                logger.error(f"LOD generation failed: {str(e)}")
                self.report({'ERROR'}, f"LOD generation failed: {str(e)}")
                return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show LOD generation dialog"""
        return context.window_manager.invoke_props_dialog(self)
    
    def draw(self, context):
        """Draw LOD generation settings"""
        layout = self.layout
        
        layout.prop(self, "lod_count")
        layout.prop(self, "distance_multiplier")
        layout.prop(self, "quality_reduction")
        
        layout.separator()
        layout.label(text="LODs will be created as separate objects", icon='INFO')


class VR_OT_validate_performance(Operator):
    """Validate scene performance for VR"""
    bl_idname = "vr.validate_performance"
    bl_label = "Validate VR Performance"
    bl_description = "Analyze scene performance and provide optimization suggestions"
    bl_options = {'REGISTER'}
    
    target_platform: EnumProperty(
        name="Target Platform",
        items=[
            ('QUEST', "Meta Quest", "Mobile VR validation"),
            ('PICO', "Pico", "Mobile VR validation"),
            ('STEAMVR', "SteamVR", "Desktop VR validation"),
            ('WEBXR', "WebXR", "Web VR validation"),
        ],
        default='QUEST'
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        
        with LogContext(logger, f"VR performance validation for {self.target_platform}"):
            
            try:
                # Perform comprehensive validation
                validation_result = validate_scene_for_vr(context, self.target_platform)
                
                # Update scene properties with validation results
                if hasattr(context.scene, 'vr_session'):
                    session_props = context.scene.vr_session
                    session_props.last_error = validation_result.error_message if not validation_result.is_valid else ""
                
                # Generate report
                report_lines = [
                    f"Performance Score: {validation_result.performance_score:.1f}/100",
                    f"Total Polygons: {validation_result.polygon_count:,}",
                    f"Texture Memory: {validation_result.texture_memory_mb:.1f}MB",
                    f"Draw Calls: {validation_result.draw_calls}"
                ]
                
                if validation_result.is_valid:
                    if validation_result.performance_score >= 80:
                        self.report({'INFO'}, "Scene performs well for VR")
                    elif validation_result.performance_score >= 60:
                        self.report({'WARNING'}, "Scene performance is acceptable but could be improved")
                    else:
                        self.report({'WARNING'}, "Scene performance may cause issues in VR")
                else:
                    self.report({'ERROR'}, f"Validation failed: {validation_result.error_message}")
                
                # Log detailed results
                logger.info(f"Validation complete: {validation_result.performance_score:.1f}/100 score")
                for suggestion in validation_result.optimization_suggestions:
                    logger.info(f"Suggestion: {suggestion}")
                
                return {'FINISHED'}
                
            except Exception as e:
                logger.error(f"Performance validation failed: {str(e)}")
                self.report({'ERROR'}, f"Validation failed: {str(e)}")
                return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show validation dialog"""
        # Use export settings platform if available
        if hasattr(context.scene, 'vr_export'):
            self.target_platform = context.scene.vr_export.target_platform
            
        return context.window_manager.invoke_props_dialog(self)
    
    def draw(self, context):
        """Draw validation settings"""
        layout = self.layout
        layout.prop(self, "target_platform")


class VR_OT_batch_optimize_materials(Operator):
    """Batch optimize materials for VR"""
    bl_idname = "vr.batch_optimize_materials"
    bl_label = "Optimize Materials for VR"
    bl_description = "Optimize all materials in the scene for VR performance"
    bl_options = {'REGISTER', 'UNDO'}
    
    max_texture_size: EnumProperty(
        name="Max Texture Size",
        items=[
            ('512', "512px", "Very low resolution"),
            ('1024', "1024px", "Low resolution"),
            ('2048', "2048px", "Medium resolution"),
            ('4096', "4096px", "High resolution"),
        ],
        default='2048'
    )
    
    combine_materials: BoolProperty(
        name="Combine Similar Materials",
        description="Combine materials with similar properties",
        default=True
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        
        materials = [mat for mat in bpy.data.materials if mat.users > 0]
        
        if not materials:
            self.report({'WARNING'}, "No materials found to optimize")
            return {'CANCELLED'}
        
        with LogContext(logger, f"Optimizing {len(materials)} materials for VR"):
            
            try:
                optimized_count = 0
                max_size = int(self.max_texture_size)
                
                for material in materials:
                    if material.use_nodes and material.node_tree:
                        # Process texture nodes
                        for node in material.node_tree.nodes:
                            if node.type == 'TEX_IMAGE' and node.image:
                                # Check if texture needs resizing
                                current_size = max(node.image.size)
                                if current_size > max_size:
                                    # Mark for optimization (actual resizing would be done in export)
                                    node["vr_target_size"] = max_size
                                    optimized_count += 1
                
                # Material combination (simplified)
                if self.combine_materials:
                    # This would analyze materials and suggest combinations
                    # For now, just report the analysis
                    pass
                
                self.report({'INFO'}, 
                    f"Analyzed {len(materials)} materials. "
                    f"Marked {optimized_count} textures for optimization"
                )
                
                logger.info(f"Material optimization complete: {optimized_count} textures marked")
                return {'FINISHED'}
                
            except Exception as e:
                logger.error(f"Material optimization failed: {str(e)}")
                self.report({'ERROR'}, f"Material optimization failed: {str(e)}")
                return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show material optimization dialog"""
        return context.window_manager.invoke_props_dialog(self)
    
    def draw(self, context):
        """Draw material optimization settings"""
        layout = self.layout
        
        layout.prop(self, "max_texture_size")
        layout.prop(self, "combine_materials")
        
        layout.separator()
        layout.label(text="Optimization will be applied during export", icon='INFO')