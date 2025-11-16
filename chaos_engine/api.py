"""
API REST pour le chaos engineering.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime
import sys
from pathlib import Path

# Ajouter le répertoire parent au path pour les imports
sys.path.insert(0, str(Path(__file__).parent.parent))

try:
    from chaos_engine.types import (
        ProviderType,
        ResourceType,
        ChaosAction,
        ResourceIdentifier,
        ChaosExperiment,
        ExperimentResult,
        ProviderConfig,
    )
    from chaos_engine.providers import create_provider
except ImportError:
    # Fallback pour les imports relatifs si exécuté comme module
    from .types import (
        ProviderType,
        ResourceType,
        ChaosAction,
        ResourceIdentifier,
        ChaosExperiment,
        ExperimentResult,
        ProviderConfig,
    )
    from .providers import create_provider

app = FastAPI(
    title="Chaos Engine API",
    description="API REST pour le chaos engineering multi-providers",
    version="0.1.0"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Stockage en mémoire (à remplacer par une base de données en production)
experiments_store: Dict[str, ChaosExperiment] = {}
results_store: Dict[str, ExperimentResult] = {}


class ResourceListRequest(BaseModel):
    """Requête pour lister les ressources."""
    provider: ProviderType
    resource_type: ResourceType
    filters: Optional[Dict[str, Any]] = None


class ActionRequest(BaseModel):
    """Requête pour exécuter une action."""
    provider: ProviderType
    resource: ResourceIdentifier
    action: ChaosAction
    parameters: Optional[Dict[str, Any]] = None


class ExperimentRequest(BaseModel):
    """Requête pour créer une expérience."""
    name: str
    description: Optional[str] = None
    provider: ProviderType
    resources: List[ResourceIdentifier]
    actions: List[ChaosAction]
    duration: Optional[int] = None
    parameters: Optional[Dict[str, Any]] = None


@app.get("/")
async def root():
    """Point d'entrée de l'API."""
    return {
        "name": "Chaos Engine API",
        "version": "0.1.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Endpoint de santé."""
    return {"status": "healthy"}


@app.post("/api/v1/resources/list", response_model=List[Dict[str, Any]])
async def list_resources(request: ResourceListRequest):
    """
    Liste les ressources disponibles pour un provider.
    """
    try:
        config = ProviderConfig(
            provider_type=request.provider,
            credentials={}  # À charger depuis la configuration
        )
        
        provider = create_provider(request.provider, config)
        await provider.initialize()
        
        resources = await provider.list_resources(
            request.resource_type,
            request.filters
        )
        
        await provider.cleanup()
        
        return [
            {
                "resource_id": r.resource_id,
                "region": r.region,
                "namespace": r.namespace
            }
            for r in resources
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/actions/execute")
async def execute_action(request: ActionRequest):
    """
    Exécute une action de chaos sur une ressource.
    """
    try:
        config = ProviderConfig(
            provider_type=request.provider,
            credentials={}
        )
        
        provider = create_provider(request.provider, config)
        await provider.initialize()
        
        success = await provider.execute_action(
            request.resource,
            request.action,
            request.parameters
        )
        
        await provider.cleanup()
        
        if not success:
            raise HTTPException(status_code=500, detail="Échec de l'exécution de l'action")
        
        return {
            "success": True,
            "message": f"Action {request.action.value} exécutée avec succès"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/experiments", response_model=Dict[str, Any])
async def create_experiment(request: ExperimentRequest):
    """
    Crée une nouvelle expérience de chaos.
    """
    try:
        experiment = ChaosExperiment(
            experiment_id=str(uuid.uuid4()),
            name=request.name,
            description=request.description,
            provider=request.provider,
            resources=request.resources,
            actions=request.actions,
            duration=request.duration,
            parameters=request.parameters or {}
        )
        
        experiments_store[experiment.experiment_id] = experiment
        
        return {
            "experiment_id": experiment.experiment_id,
            "status": "created",
            "created_at": experiment.created_at.isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/experiments/{experiment_id}/run")
async def run_experiment(experiment_id: str, background_tasks: BackgroundTasks):
    """
    Exécute une expérience de chaos.
    """
    if experiment_id not in experiments_store:
        raise HTTPException(status_code=404, detail="Expérience non trouvée")
    
    experiment = experiments_store[experiment_id]
    
    # Exécuter en arrière-plan
    background_tasks.add_task(execute_experiment_task, experiment)
    
    return {
        "experiment_id": experiment_id,
        "status": "running",
        "message": "Expérience démarrée en arrière-plan"
    }


async def execute_experiment_task(experiment: ChaosExperiment):
    """Tâche d'exécution d'expérience en arrière-plan."""
    try:
        config = ProviderConfig(
            provider_type=experiment.provider,
            credentials={}
        )
        
        provider = create_provider(experiment.provider, config)
        await provider.initialize()
        
        result = await provider.run_experiment(experiment)
        
        results_store[experiment.experiment_id] = result
        
        await provider.cleanup()
    except Exception as e:
        result = ExperimentResult(
            experiment_id=experiment.experiment_id,
            status="failed",
            success=False,
            error_message=str(e)
        )
        results_store[experiment.experiment_id] = result


@app.get("/api/v1/experiments/{experiment_id}", response_model=Dict[str, Any])
async def get_experiment(experiment_id: str):
    """
    Récupère les détails d'une expérience.
    """
    if experiment_id not in experiments_store:
        raise HTTPException(status_code=404, detail="Expérience non trouvée")
    
    experiment = experiments_store[experiment_id]
    result = results_store.get(experiment_id)
    
    return {
        "experiment": {
            "experiment_id": experiment.experiment_id,
            "name": experiment.name,
            "description": experiment.description,
            "provider": experiment.provider.value,
            "created_at": experiment.created_at.isoformat()
        },
        "result": result.dict() if result else None
    }


@app.get("/api/v1/experiments", response_model=List[Dict[str, Any]])
async def list_experiments():
    """
    Liste toutes les expériences.
    """
    return [
        {
            "experiment_id": exp.experiment_id,
            "name": exp.name,
            "provider": exp.provider.value,
            "created_at": exp.created_at.isoformat(),
            "status": results_store.get(exp.experiment_id, {}).get("status") if exp.experiment_id in results_store else "pending"
        }
        for exp in experiments_store.values()
    ]


@app.get("/api/v1/providers", response_model=List[str])
async def list_providers():
    """
    Liste tous les providers supportés.
    """
    return [p.value for p in ProviderType]


@app.get("/api/v1/resource-types", response_model=List[str])
async def list_resource_types():
    """
    Liste tous les types de ressources supportés.
    """
    return [r.value for r in ResourceType]


@app.get("/api/v1/actions", response_model=List[str])
async def list_actions():
    """
    Liste toutes les actions de chaos disponibles.
    """
    return [a.value for a in ChaosAction]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

