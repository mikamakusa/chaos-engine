"""
Provider Kubernetes pour le chaos engineering.
"""

from typing import List, Optional, Dict, Any
from kubernetes import client, config
from kubernetes.client.rest import ApiException

from .base import BaseProvider
from ..types import (
    ResourceType,
    ResourceIdentifier,
    ChaosAction,
    ProviderConfig,
    ProviderType,
)


class KubernetesProvider(BaseProvider):
    """Provider pour Kubernetes."""
    
    def __init__(self, config: ProviderConfig):
        super().__init__(config)
        self.core_v1 = None
        self.apps_v1 = None
        self.default_namespace = "default"
    
    async def initialize(self) -> bool:
        """Initialise la connexion Kubernetes."""
        try:
            credentials = self.config.credentials
            
            if 'kubeconfig' in credentials:
                # Charger depuis un fichier kubeconfig
                config.load_kube_config(config_file=credentials['kubeconfig'])
            elif 'in_cluster' in credentials and credentials['in_cluster']:
                # Charger depuis le cluster (pod)
                config.load_incluster_config()
            else:
                # Charger depuis le kubeconfig par défaut
                config.load_kube_config()
            
            self.core_v1 = client.CoreV1Api()
            self.apps_v1 = client.AppsV1Api()
            
            # Test de connexion
            self.core_v1.list_namespaces()
            
            self._initialized = True
            return True
        except Exception as e:
            print(f"Erreur d'initialisation Kubernetes: {e}")
            return False
    
    async def list_resources(
        self,
        resource_type: ResourceType,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ResourceIdentifier]:
        """Liste les ressources Kubernetes."""
        if not self._initialized:
            await self.initialize()
        
        resources = []
        namespace = filters.get('namespace') if filters else None
        
        try:
            if resource_type == ResourceType.POD:
                if namespace:
                    pods = self.core_v1.list_namespaced_pod(namespace)
                else:
                    pods = self.core_v1.list_pod_for_all_namespaces()
                
                for pod in pods.items:
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.KUBERNETES,
                        resource_type=ResourceType.POD,
                        resource_id=pod.metadata.name,
                        namespace=pod.metadata.namespace
                    ))
            
            elif resource_type == ResourceType.NODE:
                nodes = self.core_v1.list_node()
                for node in nodes.items:
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.KUBERNETES,
                        resource_type=ResourceType.NODE,
                        resource_id=node.metadata.name
                    ))
            
            elif resource_type == ResourceType.DEPLOYMENT:
                if namespace:
                    deployments = self.apps_v1.list_namespaced_deployment(namespace)
                else:
                    deployments = self.apps_v1.list_deployment_for_all_namespaces()
                
                for deployment in deployments.items:
                    resources.append(ResourceIdentifier(
                        provider=ProviderType.KUBERNETES,
                        resource_type=ResourceType.DEPLOYMENT,
                        resource_id=deployment.metadata.name,
                        namespace=deployment.metadata.namespace
                    ))
        except ApiException as e:
            print(f"Erreur lors de la liste des ressources: {e}")
        
        return resources
    
    async def execute_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction,
        parameters: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Exécute une action de chaos sur Kubernetes."""
        if not self._initialized:
            await self.initialize()
        
        try:
            namespace = resource.namespace or self.default_namespace
            
            if resource.resource_type == ResourceType.POD:
                if action == ChaosAction.TERMINATE:
                    self.core_v1.delete_namespaced_pod(
                        name=resource.resource_id,
                        namespace=namespace
                    )
                elif action == ChaosAction.RESTART:
                    # Supprimer le pod pour forcer un redémarrage
                    self.core_v1.delete_namespaced_pod(
                        name=resource.resource_id,
                        namespace=namespace
                    )
                else:
                    return False
                return True
            
            elif resource.resource_type == ResourceType.DEPLOYMENT:
                if action == ChaosAction.TERMINATE:
                    # Mettre à l'échelle à 0
                    self.apps_v1.patch_namespaced_deployment_scale(
                        name=resource.resource_id,
                        namespace=namespace,
                        body={'spec': {'replicas': 0}}
                    )
                elif action == ChaosAction.RESTART:
                    # Redémarrer en touchant une annotation
                    self.apps_v1.patch_namespaced_deployment(
                        name=resource.resource_id,
                        namespace=namespace,
                        body={
                            'spec': {
                                'template': {
                                    'metadata': {
                                        'annotations': {
                                            'chaos.engine/restartedAt': str(int(__import__('time').time()))
                                        }
                                    }
                                }
                            }
                        }
                    )
                else:
                    return False
                return True
            
            elif resource.resource_type == ResourceType.NODE:
                if action == ChaosAction.TERMINATE:
                    # Cordonner le nœud
                    self.core_v1.patch_node(
                        name=resource.resource_id,
                        body={'spec': {'unschedulable': True}}
                    )
                else:
                    return False
                return True
        except ApiException as e:
            print(f"Erreur lors de l'exécution de l'action: {e}")
            return False
        
        return False
    
    async def revert_action(
        self,
        resource: ResourceIdentifier,
        action: ChaosAction
    ) -> bool:
        """Annule une action."""
        if not self._initialized:
            await self.initialize()
        
        try:
            if resource.resource_type == ResourceType.DEPLOYMENT and action == ChaosAction.TERMINATE:
                namespace = resource.namespace or self.default_namespace
                # Rétablir l'échelle
                deployment = self.apps_v1.read_namespaced_deployment(
                    name=resource.resource_id,
                    namespace=namespace
                )
                original_replicas = deployment.spec.replicas or 1
                
                self.apps_v1.patch_namespaced_deployment_scale(
                    name=resource.resource_id,
                    namespace=namespace,
                    body={'spec': {'replicas': original_replicas}}
                )
                return True
            
            elif resource.resource_type == ResourceType.NODE and action == ChaosAction.TERMINATE:
                # Décordonner le nœud
                self.core_v1.patch_node(
                    name=resource.resource_id,
                    body={'spec': {'unschedulable': False}}
                )
                return True
        except ApiException as e:
            print(f"Erreur lors de l'annulation: {e}")
            return False
        
        return False
    
    async def get_resource_status(
        self,
        resource: ResourceIdentifier
    ) -> Dict[str, Any]:
        """Récupère le statut d'une ressource Kubernetes."""
        if not self._initialized:
            await self.initialize()
        
        try:
            namespace = resource.namespace or self.default_namespace
            
            if resource.resource_type == ResourceType.POD:
                pod = self.core_v1.read_namespaced_pod(
                    name=resource.resource_id,
                    namespace=namespace
                )
                return {
                    'phase': pod.status.phase,
                    'ready': pod.status.container_statuses[0].ready if pod.status.container_statuses else False
                }
            
            elif resource.resource_type == ResourceType.DEPLOYMENT:
                deployment = self.apps_v1.read_namespaced_deployment(
                    name=resource.resource_id,
                    namespace=namespace
                )
                return {
                    'replicas': deployment.spec.replicas,
                    'ready_replicas': deployment.status.ready_replicas
                }
            
            elif resource.resource_type == ResourceType.NODE:
                node = self.core_v1.read_node(name=resource.resource_id)
                return {
                    'ready': any(
                        condition.type == 'Ready' and condition.status == 'True'
                        for condition in node.status.conditions
                    ),
                    'unschedulable': node.spec.unschedulable
                }
        except ApiException as e:
            return {'error': str(e)}
        
        return {}
    
    async def cleanup(self) -> None:
        """Nettoie les connexions Kubernetes."""
        self.core_v1 = None
        self.apps_v1 = None
        self._initialized = False

