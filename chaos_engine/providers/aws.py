"""
Provider AWS pour le chaos engineering.
"""

import boto3
from typing import List, Optional, Dict, Any
from botocore.exceptions import ClientError

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class AWSProvider(BaseProvider):
    """Provider pour AWS."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.ec2_client = None
        self.region = config.region or "us-east-1"
    
    async def initialize(self) -> bool:
        """Initialise la connexion AWS."""
        try:
            credentials = self.config.credentials
            
            self.ec2_client = boto3.client(
                'ec2',
                aws_access_key_id=credentials.get('access_key_id'),
                aws_secret_access_key=credentials.get('secret_access_key'),
                region_name=self.region
            )
            
            # Test de connexion
            self.ec2_client.describe_regions()
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation AWS: {e}")
            return False
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources AWS."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        
        if resource_type == ResourceType.VM:
            try:
                response = self.ec2_client.describe_instances()
                for reservation in response.get('Reservations', []):
                    for instance in reservation.get('Instances', []):
                        resources.append(ResourceIdentifier(
                            provider=ProviderType.AWS,
                            resource_type=ResourceType.VM,
                            resource_id=instance['InstanceId'],
                            region=self.region
                        ))
            except ClientError as e:
                print(f"Erreur lors de la liste des instances: {e}")
        
        return resources
    
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Exécute une action de chaos sur AWS."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                if action == ChaosAction.TERMINATE:
                    self.ec2_client.terminate_instances(
                        InstanceIds=[resource.resource_id]
                    )
                elif action == ChaosAction.STOP:
                    self.ec2_client.stop_instances(
                        InstanceIds=[resource.resource_id]
                    )
                elif action == ChaosAction.RESTART:
                    self.ec2_client.reboot_instances(
                        InstanceIds=[resource.resource_id]
                    )
                else:
                    return False
                return True
        except ClientError as e:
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
                self.ec2_client.start_instances(
                    InstanceIds=[resource.resource_id]
                )
                return True
        except ClientError as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource AWS."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.VM:
                response = self.ec2_client.describe_instances(
                    InstanceIds=[resource.resource_id]
                )
                if response['Reservations']:
                    instance = response['Reservations'][0]['Instances'][0]
                    return {
                        'state': instance['State']['Name'],
                        'instance_type': instance.get('InstanceType'),
                        'launch_time': instance.get('LaunchTime').isoformat() if instance.get('LaunchTime') else None
                    }
        except ClientError as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions AWS."""
        self.ec2_client = None
        self._initialized = False

