#!/usr/bin/env python3
"""
Script Python pour démarrer l'interface graphique Streamlit.
"""

import sys
from pathlib import Path

# Ajouter le répertoire racine au PYTHONPATH
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# Importer et exécuter Streamlit
import streamlit.web.cli as stcli

if __name__ == "__main__":
    sys.argv = ["streamlit", "run", str(project_root / "chaos_engine" / "gui.py")]
    stcli.main()

