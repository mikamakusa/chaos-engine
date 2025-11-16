#!/bin/bash
# Script pour démarrer l'API REST

# S'assurer que nous sommes dans le bon répertoire
cd "$(dirname "$0")"

# Exécuter avec Python pour permettre les imports
python -m chaos_engine.api

