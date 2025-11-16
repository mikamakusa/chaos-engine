"""
Provider DigitalOcean pour le chaos engineering.
"""

from typing import List, Optional, Dict, Any
import digitalocean

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class DigitalOceanProvider(BaseProvider):
    """Provider pour DigitalOcean."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.manager = None
    
    async def initialize(self) -> bool:
        """Initialise la connexion DigitalOcean."""
        try:
            credentials = self.config.credentials
            token = credentials.get('token')
            
            self.manager = digitalocean.Manager(token=token)
            
            # Test de connexion
            self.manager.get_all_droplets()
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation DigitalOcean: {e}")
            return False
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources DigitalOcean."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                droplets = self.manager.get_all_droplets()
                for droplet in droplets:
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.DIGITALOCEAN,
                        resource_type=ResourceType.VM,
                        resource_id=str(droplet.id),
                        region=droplet.region['slug']
                    ))
            except Exception as e:
                print(f"Erreur lors de la liste des droplets: {e}")
        
        return resources
    
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Exécute une action de chaos sur DigitalOcean."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                droplet = digitalocean.Droplet.get_object(
                    self.manager,
                    resource.resource_id
                )
                
                if action == ChaosAction.TERMINATE:
                    droplet.destroy()
                elif action == ChaosAction.STOP:
                    droplet.power_off()
                elif action == ChaosAction.RESTART:
                    droplet.reboot()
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
        """Annule une action (démarre un droplet arrêté)."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM and action == ChaosAction.STOP:
                droplet = digitalocean.Droplet.get_object(
                    self.manager,
                    resource.resource_id
                )
                droplet.power_on()
                return True
        except Exception as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource DigitalOcean."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                droplet = digitalocean.Droplet.get_object(
                    self.manager,
                    resource.resource_id
                )
                
                return {
                    'status': droplet.status,
                    'size': droplet.size['slug'],
                    'region': droplet.region['slug']
                }
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions DigitalOcean."""
        self.manager = None
        self._initialized = False

