"""
VR Optimization UI panels for KODA VR Exporter
Optimization interface components
"""

import bpy
from bpy.types import Panel

# Re-export panels from main_panels for compatibility  
from .main_panels import VIEW3D_PT_vr_export_optimization, VIEW3D_PT_vr_performance_monitor