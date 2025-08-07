"""
Property definitions for KODA VR Exporter
Defines all user-configurable settings and runtime state properties
"""

import bpy
from bpy.props import (
    EnumProperty, StringProperty, BoolProperty, 
    FloatProperty, IntProperty, CollectionProperty
)
from bpy.types import PropertyGroup


class VRExportProperties(PropertyGroup):
    """Main VR export settings"""
    
    # Target Platform
    target_platform: EnumProperty(
        name="Target Platform",
        description="VR platform to optimize export for",
        items=[
            ('QUEST', "Meta Quest", "Optimize for Meta Quest (Mobile VR)", 'OUTLINER_OB_ARMATURE', 0),
            ('PICO', "Pico", "Optimize for Pico headsets (Mobile VR)", 'OUTLINER_OB_ARMATURE', 1),
            ('STEAMVR', "SteamVR", "Desktop VR via SteamVR", 'DESKTOP', 2),
            ('WEBXR', "WebXR", "Browser-based VR experiences", 'WORLD', 3),
            ('UNITY', "Unity VR", "Export for Unity VR projects", 'UNITY', 4),
            ('UNREAL', "Unreal VR", "Export for Unreal Engine VR", 'UNREAL', 5),
        ],
        default='QUEST'
    )
    
    # Export Settings
    export_path: StringProperty(
        name="Export Path",
        description="Directory to export VR-optimized assets",
        default="//VR_Export/",
        subtype='DIR_PATH'
    )
    
    export_format: EnumProperty(
        name="Export Format",
        description="File format for VR export",
        items=[
            ('GLTF', "glTF 2.0", "Web-compatible, widely supported", 'FILE_3D', 0),
            ('FBX', "FBX", "Industry standard for game engines", 'FILE_3D', 1),
            ('USD', "USD", "Universal Scene Description", 'FILE_3D', 2),
        ],
        default='GLTF'
    )
    
    # Quality Settings
    quality_preset: EnumProperty(
        name="Quality Preset",
        description="Predefined quality settings for different use cases",
        items=[
            ('MAXIMUM', "Maximum Quality", "Highest quality, desktop VR", 'PREFERENCES', 0),
            ('HIGH', "High Quality", "Good balance for most VR platforms", 'PREFERENCES', 1),
            ('MOBILE', "Mobile Optimized", "Aggressive optimization for mobile VR", 'PREFERENCES', 2),
            ('CUSTOM', "Custom", "Manual control over all settings", 'PREFERENCES', 3),
        ],
        default='HIGH'
    )
    
    # Advanced Settings (visible when quality_preset == 'CUSTOM')
    max_poly_count: IntProperty(
        name="Max Polygon Count (K)",
        description="Maximum total polygon count in thousands",
        default=100,
        min=1,
        max=1000
    )
    
    texture_resolution: EnumProperty(
        name="Max Texture Resolution",
        description="Maximum texture resolution for VR optimization",
        items=[
            ('512', "512px", "Very low resolution, maximum performance", '', 0),
            ('1024', "1024px", "Low resolution, good performance", '', 1),
            ('2048', "2048px", "Medium resolution, balanced quality", '', 2),
            ('4096', "4096px", "High resolution, desktop VR", '', 3),
        ],
        default='2048'
    )
    
    # Export Options
    export_materials: BoolProperty(
        name="Export Materials",
        description="Include materials and textures in export",
        default=True
    )
    
    export_animations: BoolProperty(
        name="Export Animations",
        description="Include animations in VR export",
        default=True
    )
    
    export_lights: BoolProperty(
        name="Export Lights",
        description="Include light sources (may require baking for VR)",
        default=False
    )
    
    export_cameras: BoolProperty(
        name="Export Cameras",
        description="Include camera objects for reference",
        default=False
    )
    
    # File Organization
    organize_by_material: BoolProperty(
        name="Organize by Material",
        description="Group objects by material for easier VR asset management",
        default=True
    )
    
    create_manifest: BoolProperty(
        name="Create Platform Manifest",
        description="Generate platform-specific configuration files",
        default=True
    )

class VROptimizationProperties(PropertyGroup):
    """VR-specific optimization settings"""
    
    # Geometry Optimization
    auto_optimize: BoolProperty(
        name="Auto-Optimize Scene",
        description="Automatically apply VR optimizations before export",
        default=True
    )
    
    decimate_ratio: FloatProperty(
        name="Decimation Ratio",
        description="Polygon reduction ratio (1.0 = no reduction)",
        default=0.8,
        min=0.1,
        max=1.0,
        subtype='FACTOR'
    )
    
    merge_threshold: FloatProperty(
        name="Merge Distance",
        description="Distance threshold for merging nearby vertices",
        default=0.001,
        min=0.0001,
        max=0.1,
        unit='LENGTH'
    )
    
    # Texture Optimization
    compress_textures: BoolProperty(
        name="Compress Textures",
        description="Apply texture compression for better VR performance",
        default=True
    )
    
    generate_mipmaps: BoolProperty(
        name="Generate Mipmaps",
        description="Create mipmap chains for better VR rendering",
        default=True
    )
    
    atlas_textures: BoolProperty(
        name="Atlas Small Textures",
        description="Combine small textures into atlases",
        default=False
    )
    
    # LOD Generation
    generate_lods: BoolProperty(
        name="Generate LODs",
        description="Create Level of Detail versions for VR culling",
        default=False
    )
    
    lod_count: IntProperty(
        name="LOD Levels",
        description="Number of LOD levels to generate",
        default=3,
        min=1,
        max=5
    )
    
    lod_reduction: FloatProperty(
        name="LOD Reduction Factor",
        description="Polygon reduction factor between LOD levels",
        default=0.5,
        min=0.1,
        max=0.9,
        subtype='FACTOR'
    )
    
    # Performance Features
    bake_lighting: BoolProperty(
        name="Bake Lighting",
        description="Bake dynamic lighting to textures for VR performance",
        default=False
    )
    
    remove_hidden_faces: BoolProperty(
        name="Remove Hidden Faces",
        description="Delete faces that won't be visible in VR",
        default=True
    )
    
    optimize_draw_calls: BoolProperty(
        name="Optimize Draw Calls",
        description="Merge objects to reduce VR draw calls",
        default=True
    )


class VRSessionProperties(PropertyGroup):
    """Runtime VR session state and streaming properties"""
    
    # Connection Status
    is_streaming: BoolProperty(
        name="Streaming Active",
        description="Whether VR streaming is currently active",
        default=False
    )
    
    connected_device: StringProperty(
        name="Connected Device",
        description="Name of connected VR device",
        default=""
    )
    
    connection_status: EnumProperty(
        name="Connection Status",
        description="Current VR connection state",
        items=[
            ('DISCONNECTED', "Disconnected", "No VR device connected", 'UNLINKED', 0),
            ('CONNECTING', "Connecting", "Attempting to connect to VR device", 'LINKED', 1),
            ('CONNECTED', "Connected", "VR device connected and ready", 'LINKED', 2),
            ('ERROR', "Error", "Connection error occurred", 'ERROR', 3),
        ],
        default='DISCONNECTED'
    )
    
    # Streaming Settings
    stream_quality: EnumProperty(
        name="Stream Quality",
        description="Real-time streaming quality vs performance balance",
        items=[
            ('LOW', "Low", "Maximum performance, basic quality", '', 0),
            ('MEDIUM', "Medium", "Balanced performance and quality", '', 1),
            ('HIGH', "High", "Best quality, may impact performance", '', 2),
        ],
        default='MEDIUM'
    )
    
    auto_update: BoolProperty(
        name="Auto-Update Scene",
        description="Automatically push scene changes to VR device",
        default=True
    )
    
    update_frequency: FloatProperty(
        name="Update Frequency (Hz)",
        description="How often to update the VR scene per second",
        default=30.0,
        min=1.0,
        max=90.0
    )
    
    # Network Settings
    server_port: IntProperty(
        name="Server Port",
        description="Network port for VR streaming server",
        default=8080,
        min=1024,
        max=65535
    )
    
    server_ip: StringProperty(
        name="Server IP",
        description="IP address for VR streaming (auto-detected if empty)",
        default=""
    )
    
    # Statistics (read-only, updated by streaming system)
    frames_streamed: IntProperty(
        name="Frames Streamed",
        description="Total frames sent to VR device",
        default=0
    )
    
    avg_latency: FloatProperty(
        name="Average Latency (ms)",
        description="Average network latency to VR device",
        default=0.0,
        unit='TIME'
    )
    
    last_error: StringProperty(
        name="Last Error",
        description="Last error message from VR system",
        default=""
    )
