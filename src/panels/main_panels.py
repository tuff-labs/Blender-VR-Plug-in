"""
Main UI panels for KODA VR Exporter
Tesla-grade user interface with Blender 4.x conventions
"""

import bpy
from bpy.types import Panel


class VR_PT_main_panel:
    """Base class for all VR panels"""
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'VR Export'


class VIEW3D_PT_vr_export_main(VR_PT_main_panel, Panel):
    """Main VR export panel"""
    bl_label = "KODA VR Exporter"
    bl_idname = "VIEW3D_PT_vr_export_main"
    
    @classmethod
    def poll(cls, context):
        return context.scene is not None
    
    def draw_header(self, context):
        """Draw panel header with logo/icon"""
        layout = self.layout
        layout.label(text="", icon='SCENE_DATA')
    
    def draw(self, context):
        """Draw main export panel"""
        layout = self.layout
        scene = context.scene
        vr_props = scene.vr_export
        
        # Platform Selection (Prominent)
        box = layout.box()
        box.label(text="Target Platform", icon='DESKTOP')
        box.prop(vr_props, "target_platform", text="")
        
        # Quick Export Section
        col = layout.column(align=True)
        col.scale_y = 1.3
        
        # Main export button
        export_op = col.operator("vr.export_scene", text="Export VR Scene", icon='EXPORT')
        
        # Quick actions row
        row = layout.row(align=True)
        row.operator("vr.validate_performance", text="Validate", icon='CHECKMARK')
        row.operator("vr.optimize_scene", text="Optimize", icon='MOD_DECIM')
        
        # Export Format & Path
        layout.separator()
        
        col = layout.column(align=True)
        col.prop(vr_props, "export_format")
        col.prop(vr_props, "export_path")
        
        # Quality Preset
        layout.separator()
        layout.prop(vr_props, "quality_preset", expand=True)


class VIEW3D_PT_vr_export_settings(VR_PT_main_panel, Panel):
    """VR export settings panel"""
    bl_label = "Export Settings"
    bl_idname = "VIEW3D_PT_vr_export_settings"
    bl_parent_id = "VIEW3D_PT_vr_export_main"
    bl_options = {'DEFAULT_CLOSED'}
    
    @classmethod
    def poll(cls, context):
        return context.scene is not None
    
    def draw(self, context):
        """Draw export settings"""
        layout = self.layout
        scene = context.scene
        vr_props = scene.vr_export
        
        # Content Options
        box = layout.box()
        box.label(text="Content Options", icon='MESH_DATA')
        
        col = box.column()
        col.prop(vr_props, "export_materials")
        col.prop(vr_props, "export_animations")
        col.prop(vr_props, "export_lights")
        col.prop(vr_props, "export_cameras")
        
        # Advanced Settings (shown for CUSTOM quality only)
        if vr_props.quality_preset == 'CUSTOM':
            box = layout.box()
            box.label(text="Custom Quality Settings", icon='SETTINGS')
            
            col = box.column()
            col.prop(vr_props, "max_poly_count")
            col.prop(vr_props, "texture_resolution")
        
        # File Organization
        box = layout.box()
        box.label(text="File Organization", icon='FILE_FOLDER')
        
        col = box.column()
        col.prop(vr_props, "organize_by_material")
        col.prop(vr_props, "create_manifest")


class VIEW3D_PT_vr_export_optimization(VR_PT_main_panel, Panel):
    """VR optimization panel"""
    bl_label = "VR Optimization"
    bl_idname = "VIEW3D_PT_vr_export_optimization"
    bl_parent_id = "VIEW3D_PT_vr_export_main"
    bl_options = {'DEFAULT_CLOSED'}
    
    @classmethod
    def poll(cls, context):
        return context.scene is not None
    
    def draw_header(self, context):
        """Draw optimization panel header"""
        layout = self.layout
        scene = context.scene
        opt_props = scene.vr_optimization
        
        layout.prop(opt_props, "auto_optimize", text="")
    
    def draw(self, context):
        """Draw optimization settings"""
        layout = self.layout
        scene = context.scene
        opt_props = scene.vr_optimization
        
        # Enable/disable based on auto_optimize
        layout.active = opt_props.auto_optimize
        
        # Geometry Optimization
        box = layout.box()
        box.label(text="Geometry Optimization", icon='MESH_ICOSPHERE')
        
        col = box.column()
        col.prop(opt_props, "decimate_ratio", slider=True)
        col.prop(opt_props, "merge_threshold")
        col.prop(opt_props, "remove_hidden_faces")
        
        # Texture Optimization
        box = layout.box()
        box.label(text="Texture Optimization", icon='TEXTURE')
        
        col = box.column()
        col.prop(opt_props, "compress_textures")
        col.prop(opt_props, "generate_mipmaps")
        col.prop(opt_props, "atlas_textures")
        
        # LOD Generation
        box = layout.box()
        box.label(text="Level of Detail", icon='OUTLINER_DATA_MESH')
        
        col = box.column()
        col.prop(opt_props, "generate_lods")
        
        if opt_props.generate_lods:
            sub = col.column(align=True)
            sub.prop(opt_props, "lod_count")
            sub.prop(opt_props, "lod_reduction", slider=True)
        
        # Performance Features
        box = layout.box()
        box.label(text="Performance Features", icon='FORCE_TURBULENCE')
        
        col = box.column()
        col.prop(opt_props, "bake_lighting")
        col.prop(opt_props, "optimize_draw_calls")
        
        # Optimization Actions
        layout.separator()
        
        col = layout.column(align=True)
        col.operator("vr.optimize_selected", text="Optimize Selected Objects")
        col.operator("vr.generate_lods", text="Generate LODs for Selected")
        col.operator("vr.batch_optimize_materials", text="Optimize All Materials")


class VIEW3D_PT_vr_export_streaming(VR_PT_main_panel, Panel):
    """VR streaming panel"""
    bl_label = "Real-time Streaming"
    bl_idname = "VIEW3D_PT_vr_export_streaming"
    bl_parent_id = "VIEW3D_PT_vr_export_main"
    bl_options = {'DEFAULT_CLOSED'}
    
    @classmethod
    def poll(cls, context):
        return context.scene is not None
    
    def draw_header(self, context):
        """Draw streaming panel header with status"""
        layout = self.layout
        scene = context.scene
        session_props = scene.vr_session
        
        # Status indicator
        if session_props.is_streaming:
            layout.label(text="", icon='PLAY')
        else:
            layout.label(text="", icon='PAUSE')
    
    def draw(self, context):
        """Draw streaming controls"""
        layout = self.layout
        scene = context.scene
        session_props = scene.vr_session
        
        # Connection Status
        box = layout.box()
        box.label(text="Connection Status", icon='NETWORK_DRIVE')
        
        col = box.column()
        
        # Status indicator
        if session_props.connection_status == 'CONNECTED':
            col.label(text="Connected", icon='LINKED')
            if session_props.connected_device:
                col.label(text=f"Device: {session_props.connected_device}")
        elif session_props.connection_status == 'CONNECTING':
            col.label(text="Connecting...", icon='TIME')
        elif session_props.connection_status == 'ERROR':
            col.label(text="Connection Error", icon='ERROR')
            if session_props.last_error:
                col.label(text=session_props.last_error, icon='INFO')
        else:
            col.label(text="Disconnected", icon='UNLINKED')
        
        # Streaming Controls
        layout.separator()
        
        col = layout.column(align=True)
        col.scale_y = 1.2
        
        if session_props.is_streaming:
            col.operator("vr.stop_streaming", text="Stop VR Streaming", icon='SNAP_FACE')
        else:
            col.operator("vr.start_streaming", text="Start VR Streaming", icon='PLAY')
        
        # Quick actions
        row = layout.row(align=True)
        row.operator("vr.test_connection", text="Test", icon='CHECKMARK')
        row.operator("vr.streaming_settings", text="Settings", icon='PREFERENCES')
        
        # Streaming Settings
        if session_props.is_streaming:
            layout.separator()
            
            box = layout.box()
            box.label(text="Streaming Settings", icon='SETTINGS')
            
            col = box.column()
            col.prop(session_props, "stream_quality")
            col.prop(session_props, "auto_update")
            col.prop(session_props, "update_frequency")
            
            # Performance Metrics
            if session_props.frames_streamed > 0:
                layout.separator()
                
                box = layout.box()
                box.label(text="Performance Metrics", icon='GRAPH')
                
                col = box.column()
                col.label(text=f"Frames: {session_props.frames_streamed:,}")
                col.label(text=f"Latency: {session_props.avg_latency:.1f}ms")
                
                # Performance indicator
                if session_props.avg_latency < 20:
                    col.label(text="Excellent Performance", icon='CHECKMARK')
                elif session_props.avg_latency < 50:
                    col.label(text="Good Performance", icon='BLANK1')
                else:
                    col.label(text="Performance Issues", icon='ERROR')
        
        # Server Settings
        layout.separator()
        
        box = layout.box()
        box.label(text="Server Configuration", icon='NETWORK_DRIVE')
        
        col = box.column()
        col.prop(session_props, "server_port")
        
        if session_props.server_ip:
            col.prop(session_props, "server_ip", text="IP Address")
        else:
            col.label(text="Auto-detect IP address", icon='INFO')


class VIEW3D_PT_vr_performance_monitor(VR_PT_main_panel, Panel):
    """VR performance monitoring panel"""
    bl_label = "Performance Monitor"
    bl_idname = "VIEW3D_PT_vr_performance_monitor"
    bl_parent_id = "VIEW3D_PT_vr_export_main"
    bl_options = {'DEFAULT_CLOSED'}
    
    @classmethod
    def poll(cls, context):
        return context.scene is not None
    
    def draw(self, context):
        """Draw performance monitoring"""
        layout = self.layout
        scene = context.scene
        
        # Performance validation
        col = layout.column(align=True)
        col.operator("vr.validate_performance", text="Analyze Scene Performance", icon='ANALYZE')
        
        # Scene statistics (if available from validation)
        if hasattr(scene, 'vr_validation_result'):
            layout.separator()
            
            box = layout.box()
            box.label(text="Scene Statistics", icon='INFO')
            
            # This would show results from last validation
            col = box.column()
            col.label(text="Performance data will appear here after validation")
        
        # Monitoring controls
        layout.separator()
        
        col = layout.column()
        col.operator("vr.monitor_streaming", text="Monitor Real-time Performance")
        
        # Tips and recommendations
        layout.separator()
        
        box = layout.box()
        box.label(text="VR Performance Tips", icon='LIGHT')
        
        col = box.column()
        col.label(text="• Keep polygon count under 100K for mobile VR")
        col.label(text="• Use texture atlasing to reduce draw calls")
        col.label(text="• Generate LODs for distant objects")
        col.label(text="• Bake lighting for better performance")