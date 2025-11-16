"""
Provider Outscale pour le chaos engineering.
"""

from typing import List, Optional, Dict, Any
import osc_sdk_python3 as osc

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class OutscaleProvider(BaseProvider):
    """Provider pour Outscale."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.client = None
        self.region = None
    
    async def initialize(self) -> bool:
        """Initialise la connexion Outscale."""
        try:
            credentials = self.config.credentials
            self.region = self.config.region or credentials.get('region', 'eu-west-2')
            
            self.client = osc.ApiClient(
                access_key=credentials.get('access_key'),
                secret_key=credentials.get('secret_key'),
                region=self.region
            )
            
            # Test de connexion
            read_vms = osc.ReadVmsRequest()
            self.client.ReadVms(read_vms)
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation Outscale: {e}")
            return False
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources Outscale."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                read_vms = osc.ReadVmsRequest()
                response = self.client.ReadVms(read_vms)
                
                for vm in response.get('Vms', []):
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.OUTSCALE,
                        resource_type=ResourceType.VM,
                        resource_id=vm['VmId'],
                        region=self.region
                    ))
            except Exception as e:
                print(f"Erreur lors de la liste des VMs: {e}")
        
        return resources
    
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Exécute une action de chaos sur Outscale."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                if action == ChaosAction.TERMINATE:
                    request = osc.DeleteVmsRequest(
                        VmIds=[resource.resource_id]
                    )
                    self.client.DeleteVms(request)
                elif action == ChaosAction.STOP:
                    request = osc.StopVmsRequest(
                        VmIds=[resource.resource_id]
                    )
                    self.client.StopVms(request)
                elif action == ChaosAction.RESTART:
                    request = osc.RebootVmsRequest(
                        VmIds=[resource.resource_id]
                    )
                    self.client.RebootVms(request)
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
        """Annule une action (démarre une VM arrêtée)."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM and action == ChaosAction.STOP:
                request = osc.StartVmsRequest(
                    VmIds=[resource.resource_id]
                )
                self.client.StartVms(request)
                return True
        except Exception as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource Outscale."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                request = osc.ReadVmsRequest(
                    Filters={'VmIds': [resource.resource_id]}
                )
                response = self.client.ReadVms(request)
                
                if response.get('Vms'):
                    vm = response['Vms'][0]
                    return {
                        'state': vm.get('State'),
                        'vm_type': vm.get('VmType'),
                        'subregion_name': vm.get('SubregionName')
                    }
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions Outscale."""
        self.client = None
        self._initialized = False

