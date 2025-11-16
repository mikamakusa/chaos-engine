"""
Exemple d'utilisation basique du Chaos Engine.
"""

import asyncio
from chaos_engine.types import (
    ProviderType,
    ResourceType,
    ChaosAction,
    ResourceIdentifier,
    ChaosExperiment,
    ProviderConfig,
)
from chaos_engine.providers import create_provider


async def example_list_resources():
    """Exemple : Lister les ressources."""
    # Configuration AWS (les credentials doivent être dans les variables d'environnement)
    config = ProviderConfig(
        provider_type=ProviderType.AWS,
        credentials={
            'access_key_id': 'your_access_key',
            'secret_access_key': 'your_secret_key'
        },
        region='us-east-1'
    )
    
    provider = create_provider(ProviderType.AWS, config)
    await provider.initialize()
    
    # Lister les VMs
    resources = await provider.list_resources(ResourceType.VM)
    
    print(f"Ressources trouvées: {len(resources)}")
    for resource in resources:
        print(f"  - {resource.resource_id}")
    
    await provider.cleanup()


async def example_execute_action():
    """Exemple : Exécuter une action."""
    config = ProviderConfig(
        provider_type=ProviderType.AWS,
        credentials={
            'access_key_id': 'your_access_key',
            'secret_access_key': 'your_secret_key'
        },
        region='us-east-1'
    )
    
    provider = create_provider(ProviderType.AWS, config)
    await provider.initialize()
    
    # Créer un identifiant de ressource
    resource = ResourceIdentifier(
        provider=ProviderType.AWS,
        resource_type=ResourceType.VM,
        resource_id='i-1234567890abcdef0',
        region='us-east-1'
    )
    
    # Exécuter une action
    success = await provider.execute_action(
        resource,
        ChaosAction.STOP
    )
    
    if success:
        print("Action exécutée avec succès!")
    else:
        print("Échec de l'action")
    
    await provider.cleanup()


async def example_run_experiment():
    """Exemple : Exécuter une expérience complète."""
    import uuid
    from datetime import datetime
    
    config = ProviderConfig(
        provider_type=ProviderType.AWS,
        credentials={
            'access_key_id': 'your_access_key',
            'secret_access_key': 'your_secret_key'
        },
        region='us-east-1'
    )
    
    provider = create_provider(ProviderType.AWS, config)
    await provider.initialize()
    
    # Créer une expérience
    experiment = ChaosExperiment(
        experiment_id=str(uuid.uuid4()),
        name="Test Experiment",
        description="Exemple d'expérience de chaos",
        provider=ProviderType.AWS,
        resources=[
            ResourceIdentifier(
                provider=ProviderType.AWS,
                resource_type=ResourceType.VM,
                resource_id='i-1234567890abcdef0',
                region='us-east-1'
            )
        ],
        actions=[ChaosAction.STOP],
        duration=300  # 5 minutes
    )
    
    # Exécuter l'expérience
    result = await provider.run_experiment(experiment)
    
    print(f"Expérience {result.experiment_id}:")
    print(f"  Statut: {result.status.value}")
    print(f"  Succès: {result.success}")
    if result.error_message:
        print(f"  Erreur: {result.error_message}")
    
    await provider.cleanup()


if __name__ == "__main__":
    print("Exemples d'utilisation du Chaos Engine")
    print("=" * 50)
    
    # Décommenter l'exemple à exécuter
    # asyncio.run(example_list_resources())
    # asyncio.run(example_execute_action())
    # asyncio.run(example_run_experiment())

