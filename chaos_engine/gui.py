"""
Interface graphique pour le chaos engineering.
"""

import streamlit as st
import asyncio
import json
from typing import List, Dict, Any
import requests
import sys
from pathlib import Path

# Ajouter le répertoire parent au path pour les imports
_current_dir = Path(__file__).parent
_parent_dir = _current_dir.parent
if str(_parent_dir) not in sys.path:
    sys.path.insert(0, str(_parent_dir))

# Imports absolus
from chaos_engine.types import (
    ProviderType,
    ResourceType,
    ChaosAction,
    ResourceIdentifier,
    ChaosExperiment,
)
# Note: create_provider et ChaosEngineSettings ne sont pas utilisés dans gui.py
# mais sont importés pour référence si nécessaire
try:
    from chaos_engine.providers import create_provider
    from chaos_engine.config import ChaosEngineSettings
except ImportError:
    # Ces imports ne sont pas critiques pour l'interface graphique
    # qui communique uniquement via l'API REST
    pass

# Configuration de la page
st.set_page_config(
    page_title="Chaos Engine",
    page_icon="⚡",
    layout="wide"
)

# Configuration de l'API
API_BASE_URL = st.sidebar.text_input(
    "URL de l'API",
    value="http://localhost:8000"
)


def get_providers() -> List[str]:
    """Récupère la liste des providers."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/providers")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return [p.value for p in ProviderType]


def get_resource_types() -> List[str]:
    """Récupère la liste des types de ressources."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/resource-types")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return [r.value for r in ResourceType]


def get_actions() -> List[str]:
    """Récupère la liste des actions."""
    try:
        response = requests.get(f"{API_BASE_URL}/api/v1/actions")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return [a.value for a in ChaosAction]


def main():
    """Fonction principale de l'interface graphique."""
    st.title("⚡ Chaos Engine")
    st.markdown("### Solution de chaos engineering multi-providers")
    
    # Menu latéral
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Pages",
        ["Dashboard", "Ressources", "Actions", "Expériences", "Configuration"]
    )
    
    if page == "Dashboard":
        show_dashboard()
    elif page == "Ressources":
        show_resources()
    elif page == "Actions":
        show_actions()
    elif page == "Expériences":
        show_experiments()
    elif page == "Configuration":
        show_configuration()


def show_dashboard():
    """Affiche le tableau de bord."""
    st.header("Tableau de bord")
    
    col1, col2, col3, col4 = st.columns(4)
    
    try:
        experiments = requests.get(f"{API_BASE_URL}/api/v1/experiments").json()
        
        total_experiments = len(experiments)
        running = sum(1 for exp in experiments if exp.get("status") == "running")
        completed = sum(1 for exp in experiments if exp.get("status") == "completed")
        failed = sum(1 for exp in experiments if exp.get("status") == "failed")
        
        col1.metric("Expériences totales", total_experiments)
        col2.metric("En cours", running)
        col3.metric("Terminées", completed)
        col4.metric("Échouées", failed)
        
        st.subheader("Expériences récentes")
        if experiments:
            st.dataframe(experiments)
        else:
            st.info("Aucune expérience pour le moment")
    except Exception as e:
        st.error(f"Erreur lors du chargement du dashboard: {e}")


def show_resources():
    """Affiche la page de gestion des ressources."""
    st.header("Gestion des ressources")
    
    col1, col2 = st.columns(2)
    
    with col1:
        provider = st.selectbox("Provider", get_providers())
        resource_type = st.selectbox("Type de ressource", get_resource_types())
    
    with col2:
        region = st.text_input("Région (optionnel)", "")
        namespace = st.text_input("Namespace (optionnel)", "")
    
    if st.button("Lister les ressources"):
        try:
            request_data = {
                "provider": provider,
                "resource_type": resource_type,
                "filters": {}
            }
            
            if region:
                request_data["filters"]["region"] = region
            if namespace:
                request_data["filters"]["namespace"] = namespace
            
            response = requests.post(
                f"{API_BASE_URL}/api/v1/resources/list",
                json=request_data
            )
            
            if response.status_code == 200:
                resources = response.json()
                st.success(f"{len(resources)} ressource(s) trouvée(s)")
                
                if resources:
                    st.dataframe(resources)
                else:
                    st.info("Aucune ressource trouvée")
            else:
                st.error(f"Erreur: {response.text}")
        except Exception as e:
            st.error(f"Erreur: {e}")


def show_actions():
    """Affiche la page d'exécution d'actions."""
    st.header("Exécuter une action")
    
    col1, col2 = st.columns(2)
    
    with col1:
        provider = st.selectbox("Provider", get_providers(), key="action_provider")
        resource_type = st.selectbox("Type de ressource", get_resource_types(), key="action_resource_type")
        resource_id = st.text_input("ID de la ressource", "")
        region = st.text_input("Région (optionnel)", "", key="action_region")
        namespace = st.text_input("Namespace (optionnel)", "", key="action_namespace")
    
    with col2:
        action = st.selectbox("Action", get_actions(), key="action_select")
        parameters_json = st.text_area("Paramètres (JSON)", "{}")
    
    if st.button("Exécuter l'action"):
        if not resource_id:
            st.error("L'ID de la ressource est requis")
            return
        
        try:
            parameters = json.loads(parameters_json) if parameters_json else {}
            
            request_data = {
                "provider": provider,
                "resource": {
                    "provider": provider,
                    "resource_type": resource_type,
                    "resource_id": resource_id,
                    "region": region if region else None,
                    "namespace": namespace if namespace else None
                },
                "action": action,
                "parameters": parameters
            }
            
            response = requests.post(
                f"{API_BASE_URL}/api/v1/actions/execute",
                json=request_data
            )
            
            if response.status_code == 200:
                st.success("Action exécutée avec succès!")
                st.json(response.json())
            else:
                st.error(f"Erreur: {response.text}")
        except json.JSONDecodeError:
            st.error("Format JSON invalide pour les paramètres")
        except Exception as e:
            st.error(f"Erreur: {e}")


def show_experiments():
    """Affiche la page de gestion des expériences."""
    st.header("Gestion des expériences")
    
    tab1, tab2 = st.tabs(["Créer une expérience", "Liste des expériences"])
    
    with tab1:
        st.subheader("Nouvelle expérience")
        
        name = st.text_input("Nom de l'expérience", "")
        description = st.text_area("Description (optionnel)", "")
        
        col1, col2 = st.columns(2)
        
        with col1:
            provider = st.selectbox("Provider", get_providers(), key="exp_provider")
            resource_type = st.selectbox("Type de ressource", get_resource_types(), key="exp_resource_type")
            resources_input = st.text_area(
                "Ressources (une par ligne ou séparées par des virgules)",
                ""
            )
            region = st.text_input("Région (optionnel)", "", key="exp_region")
            namespace = st.text_input("Namespace (optionnel)", "", key="exp_namespace")
        
        with col2:
            actions = st.multiselect("Actions", get_actions(), key="exp_actions")
            duration = st.number_input("Durée (secondes, 0 = permanent)", min_value=0, value=0)
            parameters_json = st.text_area("Paramètres (JSON)", "{}", key="exp_parameters")
        
        if st.button("Créer l'expérience"):
            if not name or not resources_input or not actions:
                st.error("Le nom, les ressources et les actions sont requis")
                return
            
            try:
                # Parser les ressources
                if '\n' in resources_input:
                    resource_ids = [r.strip() for r in resources_input.split('\n') if r.strip()]
                else:
                    resource_ids = [r.strip() for r in resources_input.split(',') if r.strip()]
                
                resources = [
                    {
                        "provider": provider,
                        "resource_type": resource_type,
                        "resource_id": rid,
                        "region": region if region else None,
                        "namespace": namespace if namespace else None
                    }
                    for rid in resource_ids
                ]
                
                parameters = json.loads(parameters_json) if parameters_json else {}
                
                request_data = {
                    "name": name,
                    "description": description if description else None,
                    "provider": provider,
                    "resources": resources,
                    "actions": actions,
                    "duration": duration if duration > 0 else None,
                    "parameters": parameters
                }
                
                response = requests.post(
                    f"{API_BASE_URL}/api/v1/experiments",
                    json=request_data
                )
                
                if response.status_code == 200:
                    st.success("Expérience créée avec succès!")
                    experiment_id = response.json()["experiment_id"]
                    
                    if st.button("Exécuter l'expérience"):
                        run_response = requests.post(
                            f"{API_BASE_URL}/api/v1/experiments/{experiment_id}/run"
                        )
                        if run_response.status_code == 200:
                            st.success("Expérience démarrée!")
                else:
                    st.error(f"Erreur: {response.text}")
            except json.JSONDecodeError:
                st.error("Format JSON invalide pour les paramètres")
            except Exception as e:
                st.error(f"Erreur: {e}")
    
    with tab2:
        st.subheader("Expériences existantes")
        
        if st.button("Actualiser"):
            st.rerun()
        
        try:
            experiments = requests.get(f"{API_BASE_URL}/api/v1/experiments").json()
            
            if experiments:
                for exp in experiments:
                    with st.expander(f"{exp['name']} ({exp['experiment_id']})"):
                        st.json(exp)
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button(f"Voir les détails", key=f"details_{exp['experiment_id']}"):
                                detail_response = requests.get(
                                    f"{API_BASE_URL}/api/v1/experiments/{exp['experiment_id']}"
                                )
                                if detail_response.status_code == 200:
                                    st.json(detail_response.json())
                        
                        with col2:
                            if exp.get("status") != "running":
                                if st.button(f"Exécuter", key=f"run_{exp['experiment_id']}"):
                                    run_response = requests.post(
                                        f"{API_BASE_URL}/api/v1/experiments/{exp['experiment_id']}/run"
                                    )
                                    if run_response.status_code == 200:
                                        st.success("Expérience démarrée!")
                                        st.rerun()
            else:
                st.info("Aucune expérience pour le moment")
        except Exception as e:
            st.error(f"Erreur: {e}")


def show_configuration():
    """Affiche la page de configuration."""
    st.header("Configuration")
    
    st.subheader("Paramètres de l'API")
    api_url = st.text_input("URL de l'API", value=API_BASE_URL)
    
    st.subheader("Providers supportés")
    providers = get_providers()
    for provider in providers:
        st.write(f"- {provider}")
    
    st.subheader("Types de ressources")
    resource_types = get_resource_types()
    for rt in resource_types:
        st.write(f"- {rt}")
    
    st.subheader("Actions disponibles")
    actions = get_actions()
    for action in actions:
        st.write(f"- {action}")


if __name__ == "__main__":
    main()

