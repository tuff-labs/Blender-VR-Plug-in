"""
KODA VR Exporter - Blender Extension
Production-grade VR export toolkit for multiple platforms
"""

import bpy
from bpy.props import PointerProperty

# Core module imports
try:
    from . import properties
    from . import operators  
    from . import panels
    from . import utils
    from .core import logging_manager
except ImportError as e:
    import sys
    print(f"KODA VR Exporter: Import error - {e}")
    # Continue without failing completely
    properties = None
    operators = None
    panels = None
    utils = None
    logging_manager = None

# Extension metadata is now defined in blender_manifest.toml for Blender 4.2+
# Legacy bl_info kept for compatibility with older Blender versions
bl_info = {
    "name": "KODA VR Exporter",
    "author": "KODA Technologies",
    "version": (1, 0, 0),
    "blender": (4, 0, 0),  # Minimum version for compatibility
    "location": "3D Viewport > Sidebar > VR Export",
    "description": "Production-grade VR export toolkit for multiple platforms",
    "category": "Import-Export",
    "doc_url": "https://github.com/kodatech/blender-vr-extension",
    "tracker_url": "https://github.com/kodatech/blender-vr-extension/issues",
}

# Classes to register - order matters for dependencies
classes = [
    # Properties first
    properties.VRExportProperties,
    properties.VRSessionProperties,
    properties.VROptimizationProperties,
    
    # Export Operators
    operators.VR_OT_export_scene,
    
    # Streaming Operators  
    operators.VR_OT_start_streaming,
    operators.VR_OT_stop_streaming,
    operators.VR_OT_test_connection,
    operators.VR_OT_streaming_settings,
    operators.VR_OT_monitor_streaming,
    
    # Optimization Operators
    operators.VR_OT_optimize_scene,
    operators.VR_OT_optimize_selected,
    operators.VR_OT_generate_lods,
    operators.VR_OT_validate_performance,
    operators.VR_OT_batch_optimize_materials,
    
    # UI Panels
    panels.VIEW3D_PT_vr_export_main,
    panels.VIEW3D_PT_vr_export_settings,
    panels.VIEW3D_PT_vr_export_optimization,
    panels.VIEW3D_PT_vr_export_streaming,
    panels.VIEW3D_PT_vr_performance_monitor,
]


def register():
    """Register all extension classes and properties"""
    # Check if modules loaded successfully
    if not all([properties, operators, panels, logging_manager]):
        print("KODA VR Exporter: Some modules failed to load, skipping registration")
        return
    
    # Initialize logging
    logging_manager.setup_logging()
    logger = logging_manager.get_logger(__name__)
    logger.info("Initializing KODA VR Exporter...")
    
    try:
        # Register all classes
        for cls in classes:
            bpy.utils.register_class(cls)
            logger.debug(f"Registered class: {cls.__name__}")
        
        # Add properties to scene context
        bpy.types.Scene.vr_export = PointerProperty(
            type=properties.VRExportProperties,
            name="VR Export Settings"
        )
        bpy.types.Scene.vr_session = PointerProperty(
            type=properties.VRSessionProperties,
            name="VR Session State"
        )
        bpy.types.Scene.vr_optimization = PointerProperty(
            type=properties.VROptimizationProperties,
            name="VR Optimization Settings"
        )
        
        # Initialize streaming manager (lazy loading)
        bpy.types.Scene.vr_streaming_manager = None
        
        logger.info("KODA VR Exporter registered successfully!")
        
    except Exception as e:
        if logging_manager:
            logger.error(f"Failed to register KODA VR Exporter: {str(e)}")
        else:
            print(f"KODA VR Exporter registration failed: {str(e)}")
        raise


def unregister():
    """Unregister all extension classes and properties"""
    if not logging_manager:
        print("Unregistering KODA VR Exporter...")
        logger = None
    else:
        logger = logging_manager.get_logger(__name__)
        logger.info("Unregistering KODA VR Exporter...")
    
    try:
        # Clean up streaming manager if active
        if hasattr(bpy.types.Scene, 'vr_streaming_manager'):
            scene_manager = getattr(bpy.context.scene, 'vr_streaming_manager', None)
            if scene_manager and hasattr(scene_manager, 'cleanup'):
                scene_manager.cleanup()
        
        # Remove scene properties
        props_to_remove = ['vr_export', 'vr_session', 'vr_optimization', 'vr_streaming_manager']
        for prop_name in props_to_remove:
            if hasattr(bpy.types.Scene, prop_name):
                delattr(bpy.types.Scene, prop_name)
                if logger:
                    logger.debug(f"Removed scene property: {prop_name}")
        
        # Unregister classes in reverse order
        for cls in reversed(classes):
            try:
                bpy.utils.unregister_class(cls)
                if logger:
                    logger.debug(f"Unregistered class: {cls.__name__}")
            except Exception as e:
                if logger:
                    logger.warning(f"Failed to unregister {cls.__name__}: {str(e)}")
                else:
                    print(f"Failed to unregister {cls.__name__}: {str(e)}")
        
        if logger:
            logger.info("KODA VR Exporter unregistered successfully!")
        else:
            print("KODA VR Exporter unregistered successfully!")
        
    except Exception as e:
        if logger:
            logger.error(f"Error during unregistration: {str(e)}")
        else:
            print(f"Error during unregistration: {str(e)}")
        # Continue with unregistration even if there are errors


# Development helper - allows running script directly in Blender text editor
if __name__ == "__main__":
    register()