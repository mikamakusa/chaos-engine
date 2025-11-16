"""
Provider Google Cloud pour le chaos engineering.
"""

from typing import List, Optional, Dict, Any
from google.cloud import compute_v1
from google.oauth2 import service_account
import json

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class GoogleCloudProvider(BaseProvider):
    """Provider pour Google Cloud."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.instances_client = None
        self.project_id = None
        self.zone = None
    
    async def initialize(self) -> bool:
        """Initialise la connexion Google Cloud."""
        try:
            credentials = self.config.credentials
            self.project_id = credentials.get('project_id')
            self.zone = credentials.get('zone', 'us-central1-a')
            
            if 'service_account_key' in credentials:
                # Utiliser une clé de compte de service
                sa_info = json.loads(credentials['service_account_key'])
                creds = service_account.Credentials.from_service_account_info(sa_info)
            else:
                # Utiliser les credentials par défaut
                creds = None
            
            self.instances_client = compute_v1.InstancesClient(credentials=creds)
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation Google Cloud: {e}")
            return False
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources Google Cloud."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                # Lister les instances dans toutes les zones
                zones_client = compute_v1.ZonesClient()
                zones = zones_client.list(project=self.project_id)
                
                for zone in zones:
                    instances = self.instances_client.list(
                        project=self.project_id,
                        zone=zone.name
                    )
                    
                    for instance in instances:
                        resources.append(ResourceIdentifier(
                            provider=ProviderType.GOOGLE_CLOUD,
                            resource_type=ResourceType.VM,
                            resource_id=instance.id,
                            region=zone.name
                        ))
            except Exception as e:
                print(f"Erreur lors de la liste des instances: {e}")
        
        return resources
    
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Exécute une action de chaos sur Google Cloud."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                # Extraire zone et instance name depuis l'ID ou utiliser les paramètres
                zone = resource.region or self.zone
                instance_name = parameters.get('instance_name') if parameters else None
                
                if not instance_name:
                    # Essayer de récupérer le nom depuis l'ID
                    instance = self.instances_client.get(
                        project=self.project_id,
                        zone=zone,
                        instance=str(resource.resource_id)
                    )
                    instance_name = instance.name
                
                if action == ChaosAction.TERMINATE:
                    self.instances_client.delete(
                        project=self.project_id,
                        zone=zone,
                        instance=instance_name
                    )
                elif action == ChaosAction.STOP:
                    self.instances_client.stop(
                        project=self.project_id,
                        zone=zone,
                        instance=instance_name
                    )
                elif action == ChaosAction.RESTART:
                    self.instances_client.reset(
                        project=self.project_id,
                        zone=zone,
                        instance=instance_name
                    )
                else:
                    return False
                return True
        except Exception as e:
            print(f"Erreur lors de l'exécution de l'action: {e}")
            return False
        
        return False
    
    async def revert_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction
    ) -> bool:
        """Annule une action (démarre une instance arrêtée)."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM and action == ChaosAction.STOP:
                zone = resource.region or self.zone
                instance_name = resource.resource_id
                
                self.instances_client.start(
                    project=self.project_id,
                    zone=zone,
                    instance=instance_name
                )
                return True
        except Exception as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource Google Cloud."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                zone = resource.region or self.zone
                instance = self.instances_client.get(
                    project=self.project_id,
                    zone=zone,
                    instance=str(resource.resource_id)
                )
                
                return {
                    'status': instance.status,
                    'machine_type': instance.machine_type.split('/')[-1],
                    'zone': instance.zone.split('/')[-1]
                }
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions Google Cloud."""
        self.instances_client = None
        self._initialized = False

