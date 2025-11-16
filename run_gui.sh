#!/bin/bash
# Script pour démarrer l'interface graphique

# S'assurer que nous sommes dans le bon répertoire
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

# Définir PYTHONPATH pour permettre les imports
export PYTHONPATH="$SCRIPT_DIR:$PYTHONPATH"

# Exécuter Streamlit
streamlit run chaos_engine/gui.py

