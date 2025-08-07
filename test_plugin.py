#!/usr/bin/env python3
"""
Test script to validate KODA VR Exporter plugin structure
Run this outside of Blender to check for import issues
"""

import sys
import os
import importlib.util

def test_plugin_structure():
    """Test plugin structure without Blender"""
    
    # Add src to path
    src_path = os.path.join(os.path.dirname(__file__), 'src')
    if src_path not in sys.path:
        sys.path.insert(0, src_path)
    
    print("Testing KODA VR Exporter plugin structure...")
    print("=" * 50)
    
    # Test basic imports (these will fail without bpy but we can catch them)
    test_modules = [
        ('properties', 'src.properties'),
        ('core.logging_manager', 'src.core.logging_manager'),
        ('utils', 'src.utils'),
        ('vr_export', 'src.vr_export'),
        ('operators', 'src.operators'),  
        ('panels', 'src.panels'),
    ]
    
    results = {}
    
    for module_name, full_path in test_modules:
        try:
            # Try to load module spec
            spec = importlib.util.find_spec(full_path.replace('src.', ''))
            if spec is None:
                results[module_name] = "[FAIL] Module not found"
                continue
                
            # Check if file exists
            if spec.origin and os.path.exists(spec.origin):
                results[module_name] = "[OK] Module file exists"
            else:
                results[module_name] = "[FAIL] Module file missing"
                
        except Exception as e:
            results[module_name] = f"[ERROR] Error: {str(e)}"
    
    # Print results
    for module, status in results.items():
        print(f"{module:20} {status}")
    
    print("\n" + "=" * 50)
    
    # Check key files
    key_files = [
        'src/__init__.py',
        'src/blender_manifest.toml',
        'src/properties.py',
        'src/operators/__init__.py',
        'src/panels/__init__.py',
        'src/core/__init__.py',
        'src/utils/__init__.py',
        'src/vr_export/__init__.py'
    ]
    
    print("Key files check:")
    all_files_exist = True
    for file_path in key_files:
        full_path = os.path.join(os.path.dirname(__file__), file_path)
        if os.path.exists(full_path):
            print(f"[OK] {file_path}")
        else:
            print(f"[FAIL] {file_path}")
            all_files_exist = False
    
    print("\n" + "=" * 50)
    
    if all_files_exist:
        print("[SUCCESS] All key files present!")
        print("\nInstallation instructions:")
        print("1. In Blender 4.2+: Edit -> Preferences -> Extensions")  
        print("2. Click 'Install from Disk'")
        print("3. Select the 'src' folder or create a zip of the src folder")
        print("4. Or for legacy: Edit -> Preferences -> Add-ons -> Install -> select __init__.py")
    else:
        print("[ERROR] Some required files are missing!")
        
    return all_files_exist

if __name__ == "__main__":
    test_plugin_structure()