"""
Interface de base pour les providers de chaos engineering.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime

from ..types import (
    ProviderType,
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ChaosExperiment,
    ExperimentResult,
    ExperimentStatus,
    ProviderConfig,
)


class BaseProvider(ABC):
    """Classe de base pour tous les providers."""
    
    def __init__(self, config: ProviderConfig):
        """
        Initialise le provider.
        
        Args:
            config: Configuration du provider
        """
        self.config = config
        self.provider_type = config.provider_type
        self._initialized = False
    
    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialise la connexion au provider.
        
        Returns:
            True si l'initialisation réussit
        """
        pass
    
    @abstractmethod
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """
        Liste les ressources disponibles.
        
        Args:
            resource_type: Type de ressource à lister
            filters: Filtres optionnels
            
        Returns:
            Liste des identifiants de ressources
        """
        pass
    
    @abstractmethod
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Exécute une action de chaos sur une ressource.
        
        Args:
            resource: Ressource cible
            action: Action à exécuter
            parameters: Paramètres optionnels de l'action
            
        Returns:
            True si l'action réussit
        """
        pass
    
    @abstractmethod
    async def revert_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction
    ) -> bool:
        """
        Annule une action de chaos précédemment exécutée.
        
        Args:
            resource: Ressource concernée
            action: Action à annuler
            
        Returns:
            True si l'annulation réussit
        """
        pass
    
    @abstractmethod
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """
        Récupère le statut d'une ressource.
        
        Args:
            resource: Ressource à vérifier
            
        Returns:
            Dictionnaire contenant le statut de la ressource
        """
        pass
    
    async def run_experiment(
        self,
        experiment: ChaosExperiment
    ) -> ExperimentResult:
        """
        Exécute une expérience de chaos complète.
        
        Args:
            experiment: Expérience à exécuter
            
        Returns:
            Résultat de l'expérience
        """
        if not self._initialized:
            await self.initialize()
        
        result = ExperimentResult(
            experiment_id=experiment.experiment_id,
            status=ExperimentStatus.RUNNING,
            started_at=datetime.utcnow()
        )
        
        try:
            affected_resources = []
            
            for resource in experiment.resources:
                for action in experiment.actions:
                    success = await self.execute_action(
                        resource,
                        action,
                        experiment.parameters
                    )
                    
                    if success:
                        affected_resources.append(resource.resource_id)
            
            result.status = ExperimentStatus.COMPLETED
            result.success = True
            result.affected_resources = affected_resources
            
        except Exception as e:
            result.status = ExperimentStatus.FAILED
            result.success = False
            result.error_message = str(e)
        
        finally:
            result.completed_at = datetime.utcnow()
            if result.started_at:
                duration = (result.completed_at - result.started_at).total_seconds()
                result.duration = int(duration)
        
        return result
    
    @abstractmethod
    async def cleanup(self) -> None:
        """
        Nettoie les ressources et ferme les connexions.
        """
        pass
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(provider={self.provider_type.value})>"

