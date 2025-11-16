"""
Provider Azure pour le chaos engineering.
"""

from typing import List, Optional, Dict, Any
from azure.identity import DefaultAzureCredential, ClientSecretCredential
from azure.mgmt.compute import ComputeManagementClient
from azure.mgmt.compute.models import VirtualMachine

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class AzureProvider(BaseProvider):
    """Provider pour Azure."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.compute_client = None
        self.subscription_id = None
        self.credential = None
    
    async def initialize(self) -> bool:
        """Initialise la connexion Azure."""
        try:
            credentials = self.config.credentials
            self.subscription_id = credentials.get('subscription_id')
            
            if 'client_id' in credentials and 'client_secret' in credentials:
                self.credential = ClientSecretCredential(
                    tenant_id=credentials.get('tenant_id'),
                    client_id=credentials.get('client_id'),
                    client_secret=credentials.get('client_secret')
                )
            else:
                self.credential = DefaultAzureCredential()
            
            self.compute_client = ComputeManagementClient(
                self.credential,
                self.subscription_id
            )
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation Azure: {e}")
            return False
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources Azure."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                vms = self.compute_client.virtual_machines.list_all()
                for vm in vms:
                    resource_group = vm.id.split('/')[4]
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.AZURE,
                        resource_type=ResourceType.VM,
                        resource_id=vm.id,
                        region=vm.location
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
        """Exécute une action de chaos sur Azure."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                # Extraire resource group et VM name depuis l'ID
                parts = resource.resource_id.split('/')
                resource_group = parts[4]
                vm_name = parts[-1]
                
                if action == ChaosAction.TERMINATE:
                    self.compute_client.virtual_machines.begin_delete(
                        resource_group,
                        vm_name
                    )
                elif action == ChaosAction.STOP:
                    self.compute_client.virtual_machines.begin_deallocate(
                        resource_group,
                        vm_name
                    )
                elif action == ChaosAction.RESTART:
                    self.compute_client.virtual_machines.begin_restart(
                        resource_group,
                        vm_name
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
        """Annule une action (démarre une VM arrêtée)."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM and action == ChaosAction.STOP:
                parts = resource.resource_id.split('/')
                resource_group = parts[4]
                vm_name = parts[-1]
                
                self.compute_client.virtual_machines.begin_start(
                    resource_group,
                    vm_name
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
        """Récupère le statut d'une ressource Azure."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                parts = resource.resource_id.split('/')
                resource_group = parts[4]
                vm_name = parts[-1]
                
                vm = self.compute_client.virtual_machines.get(
                    resource_group,
                    vm_name
                )
                
                instance_view = self.compute_client.virtual_machines.instance_view(
                    resource_group,
                    vm_name
                )
                
                power_state = None
                for status in instance_view.statuses:
                    if status.code.startswith('PowerState/'):
                        power_state = status.code.split('/')[1]
                        break
                
                return {
                    'state': power_state,
                    'vm_size': vm.hardware_profile.vm_size,
                    'location': vm.location
                }
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions Azure."""
        self.compute_client = None
        self.credential = None
        self._initialized = False

