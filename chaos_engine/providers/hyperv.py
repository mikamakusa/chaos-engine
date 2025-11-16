"""
Provider Hyper-V pour le chaos engineering (on-premise).
"""

from typing import List, Optional, Dict, Any
import subprocess
import json

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class HyperVProvider(BaseProvider):
    """Provider pour Hyper-V."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.host = None
        self.use_winrm = False
    
    async def initialize(self) -> bool:
        """Initialise la connexion Hyper-V."""
        try:
            credentials = self.config.credentials
            self.host = credentials.get('host') or self.config.endpoint or 'localhost'
            self.use_winrm = credentials.get('use_winrm', False)
            
            # Vérifier si on est sur Windows ou si WinRM est configuré
            if self.use_winrm:
                # Utiliser pywinrm pour la connexion distante
                import winrm
                self.winrm_session = winrm.Session(
                    self.host,
                    auth=(
                        credentials.get('username'),
                        credentials.get('password')
                    )
                )
            else:
                # Vérifier que nous sommes sur Windows
                import platform
                if platform.system() != 'Windows':
                    raise Exception("Hyper-V nécessite Windows ou une connexion WinRM")
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation Hyper-V: {e}")
            return False
    
    def _execute_powershell(self, command: str) -> Dict[str, Any]:
        """Exécute une commande PowerShell."""
        if self.use_winrm:
            result = self.winrm_session.run_ps(command)
            return {
                'stdout': result.std_out.decode('utf-8') if result.std_out else '',
                'stderr': result.std_err.decode('utf-8') if result.std_err else '',
                'status_code': result.status_code
            }
        else:
            # Exécution locale
            process = subprocess.run(
                ['powershell', '-Command', command],
                capture_output=True,
                text=True
            )
            return {
                'stdout': process.stdout,
                'stderr': process.stderr,
                'status_code': process.returncode
            }
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources Hyper-V."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                # Lister les VMs avec PowerShell
                command = "Get-VM | ConvertTo-Json"
                result = self._execute_powershell(command)
                
                if result['status_code'] == 0:
                    vms_data = json.loads(result['stdout'])
                    if not isinstance(vms_data, list):
                        vms_data = [vms_data]
                    
                    for vm in vms_data:
                        resources.append(ResourceIdentifier(
                            provider=ProviderType.HYPERV,
                            resource_type=ResourceType.VM,
                            resource_id=vm.get('Name'),
                            region=self.host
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
        """Exécute une action de chaos sur Hyper-V."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                vm_name = resource.resource_id
                
                if action == ChaosAction.TERMINATE:
                    # Arrêter la VM
                    command = f"Stop-VM -Name '{vm_name}' -Force"
                elif action == ChaosAction.STOP:
                    # Suspendre la VM
                    command = f"Suspend-VM -Name '{vm_name}'"
                elif action == ChaosAction.RESTART:
                    # Redémarrer la VM
                    command = f"Restart-VM -Name '{vm_name}' -Force"
                else:
                    return False
                
                result = self._execute_powershell(command)
                return result['status_code'] == 0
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
                vm_name = resource.resource_id
                command = f"Start-VM -Name '{vm_name}'"
                
                result = self._execute_powershell(command)
                return result['status_code'] == 0
        except Exception as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource Hyper-V."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                vm_name = resource.resource_id
                command = f"Get-VM -Name '{vm_name}' | ConvertTo-Json"
                
                result = self._execute_powershell(command)
                
                if result['status_code'] == 0:
                    vm_data = json.loads(result['stdout'])
                    return {
                        'state': vm_data.get('State'),
                        'status': vm_data.get('Status'),
                        'memory_assigned': vm_data.get('MemoryAssigned'),
                        'cpu_usage': vm_data.get('CPUUsage')
                    }
        except Exception as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions Hyper-V."""
        if hasattr(self, 'winrm_session'):
            del self.winrm_session
        self._initialized = False

