"""
Provider VMware pour le chaos engineering (on-premise).
"""

from typing import List, Optional, Dict, Any
from pyVim.connect import SmartConnect, Disconnect
from pyVmomi import vim
import ssl

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class VMwareProvider(BaseProvider):
    """Provider pour VMware vSphere."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.service_instance = None
        self.content = None
    
    async def initialize(self) -> bool:
        """Initialise la connexion VMware."""
        try:
            credentials = self.config.credentials
            host = credentials.get('host') or self.config.endpoint
            user = credentials.get('username')
            password = credentials.get('password')
            port = credentials.get('port', 443)
            
            # Désactiver la vérification SSL si nécessaire
            context = None
            if not self.config.verify_ssl:
                context = ssl._create_unverified_context()
            
            self.service_instance = SmartConnect(
                host=host,
                user=user,
                pwd=password,
                port=port,
                sslContext=context
            )
            
            self.content = self.service_instance.RetrieveContent()
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation VMware: {e}")
            return False
    
    def _get_vm_by_name(self, vm_name: str):
        """Récupère une VM par son nom."""
        container = self.content.rootFolder
        view_type = [vim.VirtualMachine]
        recursive = True
        
        container_view = self.content.viewManager.CreateContainerView(
            container, view_type, recursive
        )
        
        for vm in container_view.view:
            if vm.name == vm_name:
                container_view.Destroy()
                return vm
        
        container_view.Destroy()
        return None
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources VMware."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                container = self.content.rootFolder
                view_type = [vim.VirtualMachine]
                recursive = True
                
                container_view = self.content.viewManager.CreateContainerView(
                    container, view_type, recursive
                )
                
                for vm in container_view.view:
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.VMWARE,
                        resource_type=ResourceType.VM,
                        resource_id=vm.name,
                        region=vm.runtime.host.name if vm.runtime.host else None
                    ))
                
                container_view.Destroy()
            except Exception as e:
                print(f"Erreur lors de la liste des VMs: {e}")
        
        return resources
    
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Exécute une action de chaos sur VMware."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                vm = self._get_vm_by_name(resource.resource_id)
                
                if not vm:
                    return False
                
                if action == ChaosAction.TERMINATE:
                    # Power off
                    if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn:
                        task = vm.PowerOffVM_Task()
                        # Attendre la fin de la tâche
                        while task.info.state not in [vim.TaskInfo.State.success, vim.TaskInfo.State.error]:
                            pass
                elif action == ChaosAction.STOP:
                    # Suspend
                    if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn:
                        task = vm.SuspendVM_Task()
                        while task.info.state not in [vim.TaskInfo.State.success, vim.TaskInfo.State.error]:
                            pass
                elif action == ChaosAction.RESTART:
                    # Reboot
                    if vm.runtime.powerState == vim.VirtualMachinePowerState.poweredOn:
                        task = vm.ResetVM_Task()
                        while task.info.state not in [vim.TaskInfo.State.success, vim.TaskInfo.State.error]:
                            pass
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
            if resource.resource_type == ResourceType.VM and action in [ChaosAction.STOP, ChaosAction.TERMINATE]:
                vm = self._get_vm_by_name(resource.resource_id)
                
                if vm and vm.runtime.powerState != vim.VirtualMachinePowerState.poweredOn:
                    task = vm.PowerOnVM_Task()
                    while task.info.state not in [vim.TaskInfo.State.success, vim.TaskInfo.State.error]:
                        pass
                    return True
        except Exception as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource VMware."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                vm = self._get_vm_by_name(resource.resource_id)
                
                if vm:
                    return {
                        'power_state': str(vm.runtime.powerState),
                        'host': vm.runtime.host.name if vm.runtime.host else None,
                        'guest_os': vm.config.guestFullName if vm.config else None
                    }
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions VMware."""
        if self.service_instance:
            Disconnect(self.service_instance)
        self.service_instance = None
        self.content = None
        self._initialized = False

