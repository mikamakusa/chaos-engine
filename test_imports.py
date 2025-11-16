#!/usr/bin/env python3
"""
Script de test pour vérifier que les imports fonctionnent correctement.
"""

import sys
from pathlib import Path

# Simuler ce que fait Streamlit
_current_dir = Path(__file__).parent / "chaos_engine"
_parent_dir = _current_dir.parent
if str(_parent_dir) not in sys.path:
    sys.path.insert(0, str(_parent_dir))

print(f"Current dir: {_current_dir}")
print(f"Parent dir: {_parent_dir}")
print(f"Python path: {sys.path[:3]}")

try:
    from chaos_engine.types import (
        ProviderType,
        ResourceType,
        ChaosAction,
    )
    print("✓ Imports réussis depuis chaos_engine.types")
    print(f"  - ProviderType: {ProviderType.AWS}")
    print(f"  - ResourceType: {ResourceType.VM}")
    print(f"  - ChaosAction: {ChaosAction.STOP}")
except ImportError as e:
    print(f"✗ Erreur d'import: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n✓ Tous les imports fonctionnent correctement!")

