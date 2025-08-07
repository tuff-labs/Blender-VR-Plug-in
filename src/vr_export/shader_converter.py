"""
Advanced Shader Conversion System for VR
Tesla-grade material and shader optimization for all VR platforms
"""

import bpy
import json
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from mathutils import Vector, Color

from ..core.logging_manager import get_logger, LogContext


@dataclass
class ShaderProperty:
    """Unified shader property representation"""
    name: str
    value: Any
    property_type: str  # 'COLOR', 'FLOAT', 'VECTOR', 'TEXTURE'
    vr_optimized: bool = False
    platform_overrides: Dict[str, Any] = None


@dataclass
class ConvertedMaterial:
    """VR-optimized material representation"""
    name: str
    material_type: str  # 'PBR', 'UNLIT', 'VERTEX_LIT'
    properties: List[ShaderProperty]
    textures: List[Dict[str, Any]]
    render_queue: int
    double_sided: bool
    alpha_mode: str  # 'OPAQUE', 'MASK', 'BLEND'
    vr_features: Dict[str, bool]
    optimization_notes: List[str]


class VRShaderConverter:
    """Revolutionary shader conversion engine for VR platforms"""
    
    def __init__(self):
        self.logger = get_logger(__name__)
        
        # VR-optimized shader templates for each platform
        self.PLATFORM_SHADERS = {
            'QUEST': {
                'preferred_type': 'VERTEX_LIT',
                'max_textures': 4,
                'supports_pbr': False,
                'vertex_lighting': True,
                'fragment_complexity_limit': 50,
                'supports_alpha_test': True,
                'supports_alpha_blend': False  # Performance
            },
            'PICO': {
                'preferred_type': 'VERTEX_LIT',
                'max_textures': 4,
                'supports_pbr': False,
                'vertex_lighting': True,
                'fragment_complexity_limit': 50,
                'supports_alpha_test': True,
                'supports_alpha_blend': False
            },
            'STEAMVR': {
                'preferred_type': 'PBR',
                'max_textures': 8,
                'supports_pbr': True,
                'vertex_lighting': False,
                'fragment_complexity_limit': 200,
                'supports_alpha_test': True,
                'supports_alpha_blend': True
            },
            'WEBXR': {
                'preferred_type': 'PBR',
                'max_textures': 6,
                'supports_pbr': True,
                'vertex_lighting': False,
                'fragment_complexity_limit': 100,
                'supports_alpha_test': True,
                'supports_alpha_blend': True
            },
            'UNITY': {
                'preferred_type': 'PBR',
                'max_textures': 8,
                'supports_pbr': True,
                'vertex_lighting': False,
                'fragment_complexity_limit': 150,
                'supports_alpha_test': True,
                'supports_alpha_blend': True
            },
            'UNREAL': {
                'preferred_type': 'PBR',
                'max_textures': 8,
                'supports_pbr': True,
                'vertex_lighting': False,
                'fragment_complexity_limit': 180,
                'supports_alpha_test': True,
                'supports_alpha_blend': True
            }
        }
        
        # Texture type mappings for different platforms
        self.TEXTURE_MAPPINGS = {
            'QUEST': {
                'Base Color': 'MainTex',
                'Metallic': 'MetallicGlossMap',
                'Roughness': 'MetallicGlossMap',  # Combined
                'Normal Map': 'BumpMap',
                'Emission': 'EmissionMap'
            },
            'UNITY': {
                'Base Color': '_MainTex',
                'Metallic': '_MetallicGlossMap', 
                'Roughness': '_MetallicGlossMap',
                'Normal Map': '_BumpMap',
                'Emission': '_EmissionMap',
                'Occlusion': '_OcclusionMap'
            },
            'UNREAL': {
                'Base Color': 'BaseColor',
                'Metallic': 'Metallic',
                'Roughness': 'Roughness',
                'Normal Map': 'Normal',
                'Emission': 'EmissiveColor',
                'Occlusion': 'AmbientOcclusion'
            }
        }
    
    def convert_material_for_vr(self, material: bpy.types.Material, target_platform: str) -> ConvertedMaterial:
        """
        Convert Blender material to VR-optimized format
        
        Args:
            material: Blender material to convert
            target_platform: Target VR platform
            
        Returns:
            VR-optimized material representation
        """
        platform_config = self.PLATFORM_SHADERS.get(target_platform, self.PLATFORM_SHADERS['QUEST'])
        
        with LogContext(self.logger, f"Converting material '{material.name}' for {target_platform}"):
            
            # Determine optimal material type for platform
            material_type = self._determine_material_type(material, platform_config)
            
            # Extract and optimize properties
            properties = self._extract_material_properties(material, platform_config)
            
            # Process textures with VR optimizations
            textures = self._process_material_textures(material, target_platform, platform_config)
            
            # Determine render settings
            render_queue, alpha_mode = self._determine_render_settings(material, platform_config)
            
            # Generate VR-specific features
            vr_features = self._generate_vr_features(material, platform_config)
            
            # Generate optimization notes
            optimization_notes = self._generate_optimization_notes(material, platform_config)
            
            converted = ConvertedMaterial(
                name=material.name,
                material_type=material_type,
                properties=properties,
                textures=textures,
                render_queue=render_queue,
                double_sided=not material.use_backface_culling if hasattr(material, 'use_backface_culling') else False,
                alpha_mode=alpha_mode,
                vr_features=vr_features,
                optimization_notes=optimization_notes
            )
            
            self.logger.info(f"Material converted: {material_type} with {len(textures)} textures")
            return converted
    
    def batch_convert_materials(self, materials: List[bpy.types.Material], target_platform: str) -> List[ConvertedMaterial]:
        """Convert multiple materials with batch optimizations"""
        converted_materials = []
        
        with LogContext(self.logger, f"Batch converting {len(materials)} materials for {target_platform}"):
            
            # Group materials by similarity for atlas optimization
            material_groups = self._group_similar_materials(materials)
            
            for group in material_groups:
                # Convert each material in the group
                for material in group:
                    converted = self.convert_material_for_vr(material, target_platform)
                    converted_materials.append(converted)
                
                # Apply group-level optimizations
                if len(group) > 1:
                    self._apply_group_optimizations(converted_materials[-len(group):], target_platform)
        
        return converted_materials
    
    def generate_shader_code(self, converted_material: ConvertedMaterial, target_platform: str) -> Dict[str, str]:
        """
        Generate platform-specific shader code
        
        Args:
            converted_material: Converted material data
            target_platform: Target platform
            
        Returns:
            Dictionary with shader code for different stages
        """
        shader_code = {}
        
        if target_platform in ['UNITY']:
            shader_code = self._generate_unity_shader(converted_material)
        elif target_platform in ['UNREAL']:
            shader_code = self._generate_unreal_material(converted_material)
        elif target_platform in ['WEBXR']:
            shader_code = self._generate_threejs_material(converted_material)
        elif target_platform in ['QUEST', 'PICO']:
            shader_code = self._generate_mobile_vr_shader(converted_material)
        
        return shader_code
    
    def _determine_material_type(self, material: bpy.types.Material, platform_config: Dict) -> str:
        """Determine optimal material type for VR platform"""
        if not material.use_nodes:
            return 'UNLIT'
        
        if not platform_config['supports_pbr']:
            return 'VERTEX_LIT'
        
        # Analyze node complexity
        if material.node_tree:
            node_count = len(material.node_tree.nodes)
            if node_count > 10:
                return 'VERTEX_LIT' if not platform_config['supports_pbr'] else 'PBR'
        
        return platform_config['preferred_type']
    
    def _extract_material_properties(self, material: bpy.types.Material, platform_config: Dict) -> List[ShaderProperty]:
        """Extract and optimize material properties"""
        properties = []
        
        if not material.use_nodes:
            # Legacy material properties
            properties.extend([
                ShaderProperty('BaseColor', list(material.diffuse_color), 'COLOR'),
                ShaderProperty('Metallic', 0.0, 'FLOAT'),
                ShaderProperty('Roughness', 1.0, 'FLOAT')
            ])
            return properties
        
        # Extract from node tree
        if material.node_tree:
            principled_node = self._find_principled_bsdf(material.node_tree)
            if principled_node:
                properties.extend(self._extract_principled_properties(principled_node, platform_config))
        
        return properties
    
    def _find_principled_bsdf(self, node_tree) -> Optional[bpy.types.Node]:
        """Find Principled BSDF node in material"""
        for node in node_tree.nodes:
            if node.type == 'BSDF_PRINCIPLED':
                return node
        return None
    
    def _extract_principled_properties(self, node, platform_config: Dict) -> List[ShaderProperty]:
        """Extract properties from Principled BSDF node"""
        properties = []
        
        # Base Color
        if 'Base Color' in node.inputs:
            base_color_input = node.inputs['Base Color']
            if not base_color_input.is_linked:
                color_value = list(base_color_input.default_value)
                properties.append(ShaderProperty('BaseColor', color_value, 'COLOR'))
        
        # Metallic
        if 'Metallic' in node.inputs:
            metallic_input = node.inputs['Metallic']
            if not metallic_input.is_linked:
                metallic_value = metallic_input.default_value
                properties.append(ShaderProperty('Metallic', metallic_value, 'FLOAT'))
        
        # Roughness
        if 'Roughness' in node.inputs:
            roughness_input = node.inputs['Roughness']
            if not roughness_input.is_linked:
                roughness_value = roughness_input.default_value
                properties.append(ShaderProperty('Roughness', roughness_value, 'FLOAT'))
        
        # Emission
        if 'Emission' in node.inputs:
            emission_input = node.inputs['Emission']
            if not emission_input.is_linked:
                emission_color = list(emission_input.default_value)
                if sum(emission_color[:3]) > 0:  # Has emission
                    properties.append(ShaderProperty('Emission', emission_color, 'COLOR'))
        
        # Alpha
        if 'Alpha' in node.inputs:
            alpha_input = node.inputs['Alpha']
            if not alpha_input.is_linked:
                alpha_value = alpha_input.default_value
                if alpha_value < 1.0:
                    properties.append(ShaderProperty('Alpha', alpha_value, 'FLOAT'))
        
        return properties
    
    def _process_material_textures(self, material: bpy.types.Material, target_platform: str, platform_config: Dict) -> List[Dict[str, Any]]:
        """Process and optimize material textures"""
        textures = []
        
        if not material.use_nodes or not material.node_tree:
            return textures
        
        texture_mapping = self.TEXTURE_MAPPINGS.get(target_platform, self.TEXTURE_MAPPINGS['QUEST'])
        
        for node in material.node_tree.nodes:
            if node.type == 'TEX_IMAGE' and node.image:
                texture_type = self._classify_texture_node(node, material.node_tree)
                
                texture_data = {
                    'name': node.image.name,
                    'type': texture_type,
                    'platform_name': texture_mapping.get(texture_type, 'MainTex'),
                    'size': node.image.size[:],
                    'format': node.image.file_format,
                    'filepath': node.image.filepath,
                    'wrap_mode': self._determine_wrap_mode(node),
                    'filter_mode': self._determine_filter_mode(node, platform_config),
                    'compression': self._determine_compression(texture_type, target_platform),
                    'mipmap': self._should_generate_mipmaps(texture_type, platform_config)
                }
                
                textures.append(texture_data)
        
        # Limit textures based on platform constraints
        max_textures = platform_config['max_textures']
        if len(textures) > max_textures:
            textures = self._prioritize_textures(textures, max_textures)
        
        return textures
    
    def _classify_texture_node(self, node, node_tree) -> str:
        """Classify texture based on its connections and name"""
        # Check node name first
        name_lower = node.name.lower()
        if 'diffuse' in name_lower or 'albedo' in name_lower or 'color' in name_lower:
            return 'Base Color'
        elif 'normal' in name_lower or 'bump' in name_lower:
            return 'Normal Map'
        elif 'metallic' in name_lower:
            return 'Metallic'
        elif 'rough' in name_lower:
            return 'Roughness'
        elif 'emiss' in name_lower:
            return 'Emission'
        elif 'ao' in name_lower or 'occlusion' in name_lower:
            return 'Occlusion'
        
        # Check connections to determine type
        if node.outputs['Color'].is_linked:
            for link in node.outputs['Color'].links:
                socket_name = link.to_socket.name
                if 'Base Color' in socket_name:
                    return 'Base Color'
                elif 'Normal' in socket_name:
                    return 'Normal Map'
                elif 'Metallic' in socket_name:
                    return 'Metallic'
                elif 'Roughness' in socket_name:
                    return 'Roughness'
                elif 'Emission' in socket_name:
                    return 'Emission'
        
        return 'Base Color'  # Default
    
    def _determine_wrap_mode(self, node) -> str:
        """Determine texture wrap mode"""
        if hasattr(node, 'extension'):
            if node.extension == 'REPEAT':
                return 'REPEAT'
            elif node.extension == 'CLIP':
                return 'CLAMP'
        return 'REPEAT'
    
    def _determine_filter_mode(self, node, platform_config: Dict) -> str:
        """Determine texture filtering mode"""
        if hasattr(node, 'interpolation'):
            if node.interpolation == 'Linear':
                return 'BILINEAR'
            elif node.interpolation == 'Closest':
                return 'POINT'
        
        # Default based on platform performance
        return 'BILINEAR' if platform_config['supports_pbr'] else 'POINT'
    
    def _determine_compression(self, texture_type: str, target_platform: str) -> str:
        """Determine optimal texture compression"""
        compression_map = {
            'QUEST': {
                'Base Color': 'ASTC_4x4',
                'Normal Map': 'ASTC_4x4',
                'Metallic': 'ASTC_4x4',
                'Roughness': 'ASTC_4x4'
            },
            'UNITY': {
                'Base Color': 'DXT1',
                'Normal Map': 'DXTnm',
                'Metallic': 'DXT1',
                'Roughness': 'DXT1'
            },
            'WEBXR': {
                'Base Color': 'WebP',
                'Normal Map': 'PNG',
                'Metallic': 'WebP',
                'Roughness': 'WebP'
            }
        }
        
        platform_compression = compression_map.get(target_platform, compression_map['QUEST'])
        return platform_compression.get(texture_type, 'ASTC_4x4')
    
    def _should_generate_mipmaps(self, texture_type: str, platform_config: Dict) -> bool:
        """Determine if mipmaps should be generated"""
        # Always generate mipmaps for diffuse textures
        if texture_type == 'Base Color':
            return True
        
        # Generate for normal maps on desktop VR
        if texture_type == 'Normal Map' and platform_config['supports_pbr']:
            return True
        
        return False
    
    def _prioritize_textures(self, textures: List[Dict], max_count: int) -> List[Dict]:
        """Prioritize textures when platform has limits"""
        # Priority order for VR
        priority_order = ['Base Color', 'Normal Map', 'Metallic', 'Roughness', 'Emission', 'Occlusion']
        
        sorted_textures = []
        for texture_type in priority_order:
            for texture in textures:
                if texture['type'] == texture_type and texture not in sorted_textures:
                    sorted_textures.append(texture)
                    if len(sorted_textures) >= max_count:
                        break
            if len(sorted_textures) >= max_count:
                break
        
        return sorted_textures[:max_count]
    
    def _determine_render_settings(self, material: bpy.types.Material, platform_config: Dict) -> Tuple[int, str]:
        """Determine render queue and alpha mode"""
        render_queue = 2000  # Opaque default
        alpha_mode = 'OPAQUE'
        
        if material.use_nodes and material.node_tree:
            principled_node = self._find_principled_bsdf(material.node_tree)
            if principled_node and 'Alpha' in principled_node.inputs:
                alpha_value = principled_node.inputs['Alpha'].default_value
                if alpha_value < 1.0 or principled_node.inputs['Alpha'].is_linked:
                    if platform_config['supports_alpha_blend']:
                        alpha_mode = 'BLEND'
                        render_queue = 3000
                    elif platform_config['supports_alpha_test']:
                        alpha_mode = 'MASK'
                        render_queue = 2450
        
        return render_queue, alpha_mode
    
    def _generate_vr_features(self, material: bpy.types.Material, platform_config: Dict) -> Dict[str, bool]:
        """Generate VR-specific feature flags"""
        return {
            'supports_instancing': True,
            'supports_lod': True,
            'supports_culling': True,
            'vertex_lighting': platform_config['vertex_lighting'],
            'fragment_lighting': not platform_config['vertex_lighting'],
            'supports_shadows': platform_config['supports_pbr'],
            'supports_reflections': platform_config['supports_pbr']
        }
    
    def _generate_optimization_notes(self, material: bpy.types.Material, platform_config: Dict) -> List[str]:
        """Generate optimization suggestions"""
        notes = []
        
        if material.use_nodes and material.node_tree:
            node_count = len(material.node_tree.nodes)
            if node_count > platform_config['fragment_complexity_limit'] / 10:
                notes.append(f"Complex node tree ({node_count} nodes) may impact VR performance")
        
        return notes
    
    def _group_similar_materials(self, materials: List[bpy.types.Material]) -> List[List[bpy.types.Material]]:
        """Group similar materials for batch optimization"""
        # Simple grouping by material type for now
        groups = []
        current_group = []
        
        for material in materials:
            if not current_group:
                current_group.append(material)
            else:
                # Group by node usage and basic properties
                similar = (
                    material.use_nodes == current_group[0].use_nodes and
                    len(material.material_slots) == len(current_group[0].material_slots)
                )
                
                if similar:
                    current_group.append(material)
                else:
                    groups.append(current_group)
                    current_group = [material]
        
        if current_group:
            groups.append(current_group)
        
        return groups
    
    def _apply_group_optimizations(self, materials: List[ConvertedMaterial], target_platform: str) -> None:
        """Apply optimizations to grouped materials"""
        # Add texture atlas suggestions
        for material in materials:
            material.optimization_notes.append("Consider texture atlasing with similar materials")
    
    def _generate_unity_shader(self, material: ConvertedMaterial) -> Dict[str, str]:
        """Generate Unity shader code"""
        return {
            'shader': f"""
Shader "VR/{material.name}" {{
    Properties {{
        _MainTex ("Texture", 2D) = "white" {{}}
        _Color ("Color", Color) = (1,1,1,1)
        _Metallic ("Metallic", Range(0,1)) = 0.0
        _Smoothness ("Smoothness", Range(0,1)) = 0.5
    }}
    
    SubShader {{
        Tags {{ "RenderType"="Opaque" "Queue"="{material.render_queue}" }}
        LOD 200
        
        CGPROGRAM
        #pragma surface surf Standard fullforwardshadows
        #pragma target 3.0
        
        sampler2D _MainTex;
        fixed4 _Color;
        half _Metallic;
        half _Smoothness;
        
        struct Input {{
            float2 uv_MainTex;
        }};
        
        void surf (Input IN, inout SurfaceOutputStandard o) {{
            fixed4 c = tex2D (_MainTex, IN.uv_MainTex) * _Color;
            o.Albedo = c.rgb;
            o.Metallic = _Metallic;
            o.Smoothness = _Smoothness;
            o.Alpha = c.a;
        }}
        ENDCG
    }}
    FallBack "Diffuse"
}}
""",
            'properties': json.dumps([prop.__dict__ for prop in material.properties], indent=2)
        }
    
    def _generate_unreal_material(self, material: ConvertedMaterial) -> Dict[str, str]:
        """Generate Unreal Engine material description"""
        return {
            'material_graph': json.dumps({
                'material_name': material.name,
                'material_type': material.material_type,
                'properties': [prop.__dict__ for prop in material.properties],
                'textures': material.textures,
                'blend_mode': material.alpha_mode,
                'two_sided': material.double_sided
            }, indent=2)
        }
    
    def _generate_threejs_material(self, material: ConvertedMaterial) -> Dict[str, str]:
        """Generate Three.js material code"""
        return {
            'javascript': f"""
const {material.name.replace(' ', '_')}Material = new THREE.MeshStandardMaterial({{
    name: '{material.name}',
    color: 0xffffff,
    metalness: 0.0,
    roughness: 1.0,
    transparent: {str(material.alpha_mode != 'OPAQUE').lower()},
    side: {'THREE.DoubleSide' if material.double_sided else 'THREE.FrontSide'}
}});
""",
            'properties': json.dumps([prop.__dict__ for prop in material.properties], indent=2)
        }
    
    def _generate_mobile_vr_shader(self, material: ConvertedMaterial) -> Dict[str, str]:
        """Generate optimized shader for mobile VR"""
        return {
            'vertex_shader': """
attribute vec3 position;
attribute vec2 uv;
attribute vec3 normal;

uniform mat4 modelViewMatrix;
uniform mat4 projectionMatrix;
uniform mat3 normalMatrix;

varying vec2 vUv;
varying vec3 vNormal;

void main() {
    vUv = uv;
    vNormal = normalize(normalMatrix * normal);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
""",
            'fragment_shader': """
precision mediump float;

uniform sampler2D mainTexture;
uniform vec3 lightDirection;
uniform vec3 baseColor;

varying vec2 vUv;
varying vec3 vNormal;

void main() {
    vec4 texColor = texture2D(mainTexture, vUv);
    float NdotL = max(dot(vNormal, lightDirection), 0.0);
    vec3 color = texColor.rgb * baseColor * NdotL;
    gl_FragColor = vec4(color, texColor.a);
}
"""
        }


# Global converter instance
shader_converter = VRShaderConverter()

def convert_material_for_vr(material: bpy.types.Material, target_platform: str) -> ConvertedMaterial:
    """Convenience function for material conversion"""
    return shader_converter.convert_material_for_vr(material, target_platform)