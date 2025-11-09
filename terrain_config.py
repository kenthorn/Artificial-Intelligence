# terrain_config.py




"""
Terrain Configuration
=====================

This file contains easy-to-modify settings for terrain selection.
Change the ACTIVE_TERRAIN variable below to switch between different landscapes.

Available terrain types:
- 'gaussian_pyramid': Smooth Gaussian-shaped mountain (default)
- 'mountain': Simple pyramid mountain
- 'mountain_with_cubes': Mountain with embedded cube obstacles
- 'rolling_hills': Multiple rolling hills landscape
- 'canyon': Valley terrain with canyon-like features
- 'flat': Mostly flat terrain with small variations
- 'ridged': Sharp ridge terrain
"""

# Change this to experiment with different landscapes
ACTIVE_TERRAIN = 'gaussian_pyramid'

# Terrain descriptions for reference
TERRAIN_DESCRIPTIONS = {
    'gaussian_pyramid': 'Smooth Gaussian-shaped mountain - good for general testing',
    'mountain': 'Simple pyramid mountain - basic mountain shape',
    'mountain_with_cubes': 'Mountain with embedded obstacles - adds complexity',
    'rolling_hills': 'Multiple rolling hills - varied elevation changes',
    'canyon': 'Valley terrain with canyons - creates narrow passages',
    'flat': 'Mostly flat with small bumps - easier movement',
    'ridged': 'Sharp ridged terrain - challenging navigation'
}
# This module provides functions to manage terrain configuration in simulations.
def get_active_terrain():
    """Get the currently active terrain type"""
    return ACTIVE_TERRAIN
# This function retrieves the active terrain type from the configuration.
def get_terrain_description(terrain_type):
    """Get description for a terrain type"""
    return TERRAIN_DESCRIPTIONS.get(terrain_type, "No description available")
# This function returns a description for the specified terrain type.
def print_current_config():
    """Print current terrain configuration"""
    print("🏔️ Current Terrain Configuration:")
    print(f"   Active: {ACTIVE_TERRAIN}")
    print(f"   Description: {get_terrain_description(ACTIVE_TERRAIN)}")
    print()
    print("💡 To change terrain:")
    print("   1. Edit terrain_config.py")
    print("   2. Change ACTIVE_TERRAIN to one of:")
    for terrain in TERRAIN_DESCRIPTIONS:
        marker = "✅" if terrain == ACTIVE_TERRAIN else "  "
        print(f"      {marker} '{terrain}' - {TERRAIN_DESCRIPTIONS[terrain]}")
# This function prints the current terrain configuration and available options.
if __name__ == "__main__":
    print_current_config()
