"""
VR Export operators for KODA VR Exporter
Handles scene export to various VR platforms
"""

import bpy
import os
import json
from bpy.types import Operator
from bpy.props import StringProperty

from ..core.logging_manager import get_logger, LogContext
from ..vr_export import scene_processor, format_exporters  
from ..utils import file_utils, validate_scene_for_vr


class VR_OT_export_scene(Operator):
    """Export scene optimized for VR platforms"""
    bl_idname = "vr.export_scene"
    bl_label = "Export VR Scene"
    bl_description = "Export current scene optimized for the selected VR platform"
    bl_options = {'REGISTER', 'UNDO'}
    
    # Optional override for export path
    filepath: StringProperty(
        name="Export Path",
        description="Custom export path (overrides property setting)",
        default="",
        subtype='FILE_PATH'
    )
    
    def execute(self, context):
        logger = get_logger(__name__)
        vr_props = context.scene.vr_export
        
        # Use custom filepath if provided, otherwise use property setting
        export_path = self.filepath if self.filepath else vr_props.export_path
        
        if not export_path:
            self.report({'ERROR'}, "No export path specified")
            return {'CANCELLED'}
        
        with LogContext(logger, f"VR export to {vr_props.target_platform}"):
            try:
                # Validate scene and settings
                validation_result = validate_scene_for_vr(context, vr_props.target_platform)
                if not validation_result.is_valid:
                    self.report({'ERROR'}, f"Scene validation failed: {validation_result.error_message}")
                    return {'CANCELLED'}
                
                # Apply optimizations if enabled
                if context.scene.vr_optimization.auto_optimize:
                    bpy.ops.vr.optimize_scene(target_platform=vr_props.target_platform)
                
                # Process scene data
                scene_data = scene_processor.process_scene(
                    context, 
                    vr_props.target_platform,
                    vr_props.quality_preset
                )
                
                # Export using appropriate format
                exporter = format_exporters.get_exporter(vr_props.export_format)
                export_result = exporter.export(
                    scene_data=scene_data,
                    export_path=export_path,
                    platform=vr_props.target_platform,
                    settings=vr_props
                )
                
                if export_result.success:
                    # Generate platform manifest if requested
                    if vr_props.create_manifest:
                        self._create_platform_manifest(export_path, vr_props, export_result)
                    
                    self.report({'INFO'}, f"VR scene exported successfully to {export_path}")
                    logger.info(f"Export completed: {len(export_result.files_created)} files created")
                    return {'FINISHED'}
                else:
                    self.report({'ERROR'}, f"Export failed: {export_result.error_message}")
                    return {'CANCELLED'}
                    
            except Exception as e:
                logger.error(f"Unexpected error during export: {str(e)}")
                self.report({'ERROR'}, f"Export failed: {str(e)}")
                return {'CANCELLED'}
    
    def invoke(self, context, event):
        """Show file browser for export path selection"""
        if not self.filepath:
            self.filepath = context.scene.vr_export.export_path
        
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}
    
    def _create_platform_manifest(self, export_path, vr_props, export_result):
        """Create platform-specific manifest file"""
        logger = get_logger(__name__)
        
        try:
            manifest_data = {
                "platform": vr_props.target_platform,
                "export_format": vr_props.export_format,
                "quality_preset": vr_props.quality_preset,
                "exported_files": export_result.files_created,
                "optimization_settings": {
                    "max_poly_count": vr_props.max_poly_count,
                    "texture_resolution": vr_props.texture_resolution,
                    "materials_included": vr_props.export_materials,
                    "animations_included": vr_props.export_animations,
                },
                "platform_specific": self._get_platform_config(vr_props.target_platform),
                "export_timestamp": export_result.timestamp.isoformat(),
                "blender_version": bpy.app.version_string,
                "exporter_version": "1.0.0"
            }
            
            manifest_path = os.path.join(export_path, f"{vr_props.target_platform.lower()}_manifest.json")
            file_utils.write_json(manifest_path, manifest_data)
            logger.info(f"Platform manifest created: {manifest_path}")
            
        except Exception as e:
            logger.warning(f"Failed to create manifest file: {str(e)}")
    
    def _get_platform_config(self, platform):
        """Get platform-specific configuration"""
        configs = {
            'QUEST': {
                "target_api": "OpenXR",
                "recommended_settings": {
                    "render_scale": 1.0,
                    "msaa": "4x",
                    "foveated_rendering": True
                }
            },
            'PICO': {
                "target_api": "OpenXR",
                "recommended_settings": {
                    "render_scale": 1.0,
                    "msaa": "4x",
                    "hand_tracking": True
                }
            },
            'STEAMVR': {
                "target_api": "OpenVR/OpenXR",
                "recommended_settings": {
                    "render_scale": 1.4,
                    "msaa": "8x",
                    "supersampling": 1.2
                }
            },
            'WEBXR': {
                "target_api": "WebXR",
                "frameworks": ["A-Frame", "Three.js", "Babylon.js"],
                "recommended_settings": {
                    "compression": "gzip",
                    "progressive_loading": True
                }
            },
            'UNITY': {
                "target_engine": "Unity",
                "supported_versions": ["2022.3 LTS", "2023.2+"],
                "recommended_settings": {
                    "rendering_pipeline": "URP",
                    "forward_rendering": True
                }
            },
            'UNREAL': {
                "target_engine": "Unreal Engine",
                "supported_versions": ["5.1+"],
                "recommended_settings": {
                    "rendering_pipeline": "Forward",
                    "instanced_stereo": True
                }
            }
        }
        
        return configs.get(platform, {})