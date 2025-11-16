"""
Types et modèles de données pour le chaos engineering.
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from datetime import datetime
from pydantic import BaseModel, Field, validator


class ProviderType(str, Enum):
    """Types de providers supportés."""
    AWS = "aws"
    AZURE = "azure"
    GOOGLE_CLOUD = "google_cloud"
    DIGITALOCEAN = "digitalocean"
    OUTSCALE = "outscale"
    KUBERNETES = "kubernetes"
    VMWARE = "vmware"
    HYPERV = "hyperv"


class ResourceType(str, Enum):
    """Types de ressources supportées."""
    # Cloud
    VM = "vm"
    CONTAINER = "container"
    NETWORK = "network"
    STORAGE = "storage"
    LOAD_BALANCER = "load_balancer"
    DATABASE = "database"
    
    # Kubernetes
    POD = "pod"
    NODE = "node"
    DEPLOYMENT = "deployment"
    SERVICE = "service"
    NAMESPACE = "namespace"
    
    # On-premise
    HOST = "host"
    CLUSTER = "cluster"
    DATASTORE = "datastore"


class ChaosAction(str, Enum):
    """Actions de chaos disponibles."""
    TERMINATE = "terminate"
    STOP = "stop"
    RESTART = "restart"
    NETWORK_LATENCY = "network_latency"
    NETWORK_PARTITION = "network_partition"
    CPU_STRESS = "cpu_stress"
    MEMORY_STRESS = "memory_stress"
    DISK_STRESS = "disk_stress"
    CORRUPT_PACKETS = "corrupt_packets"
    LOSS_PACKETS = "loss_packets"
    THROTTLE_BANDWIDTH = "throttle_bandwidth"


class ExperimentStatus(str, Enum):
    """Statuts d'une expérience."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ResourceIdentifier(BaseModel):
    """Identifiant d'une ressource."""
    provider: ProviderType
    resource_type: ResourceType
    resource_id: str
    region: Optional[str] = None
    namespace: Optional[str] = None  # Pour Kubernetes
    
    @validator('resource_id')
    def validate_resource_id(cls, v):
        if not v or len(v.strip()) == 0:
            raise ValueError("resource_id ne peut pas être vide")
        return v.strip()


class ProviderConfig(BaseModel):
    """Configuration d'un provider."""
    provider_type: ProviderType
    credentials: Dict[str, Any] = Field(..., description="Identifiants du provider")
    region: Optional[str] = None
    endpoint: Optional[str] = None  # Pour on-premise ou custom endpoints
    verify_ssl: bool = True
    
    class Config:
        extra = "allow"


class ChaosExperiment(BaseModel):
    """Expérience de chaos."""
    experiment_id: str
    name: str
    description: Optional[str] = None
    provider: ProviderType
    resources: List[ResourceIdentifier]
    actions: List[ChaosAction]
    duration: Optional[int] = Field(None, ge=1, description="Durée en secondes")
    parameters: Dict[str, Any] = Field(default_factory=dict)
    scheduled_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    @validator('actions')
    def validate_actions(cls, v):
        if not v or len(v) == 0:
            raise ValueError("Au moins une action doit être spécifiée")
        return v
    
    @validator('resources')
    def validate_resources(cls, v):
        if not v or len(v) == 0:
            raise ValueError("Au moins une ressource doit être spécifiée")
        return v


class ExperimentResult(BaseModel):
    """Résultat d'une expérience."""
    experiment_id: str
    status: ExperimentStatus
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration: Optional[int] = None
    success: bool = False
    error_message: Optional[str] = None
    affected_resources: List[str] = Field(default_factory=list)
    metrics: Dict[str, Any] = Field(default_factory=dict)
    
    class Config:
        use_enum_values = True


__all__ = [
    'ProviderType',
    'ResourceType',
    'ChaosAction',
    'ExperimentStatus',
    'ResourceIdentifier',
    'ChaosExperiment',
    'ExperimentResult',
    'ProviderConfig',
]

