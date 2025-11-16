#!/usr/bin/env python3
"""
Interface en ligne de commande pour le chaos engineering.
"""

import argparse
import sys
import asyncio
import json
from typing import Optional
from datetime import datetime
import uuid

from .types import (
    ProviderType,
    ResourceType,
    ChaosAction,
    ResourceIdentifier,
    ChaosExperiment,
    ProviderConfig,
)
from .providers import create_provider
from .utils import setup_logging


def parse_arguments() -> argparse.Namespace:
    """Parse les arguments de la ligne de commande."""
    parser = argparse.ArgumentParser(
        prog='chaos-engine',
        description='Outil de chaos engineering multi-providers',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:
  %(prog)s list --provider aws --resource-type vm
  %(prog)s run --provider aws --resource i-123456 --action stop
  %(prog)s experiment --provider kubernetes --resource pod/my-pod --action terminate
        """
    )
    
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Mode verbeux'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 0.1.0'
    )
    
    subparsers = parser.add_subparsers(
        dest='command',
        help='Commandes disponibles',
        metavar='COMMANDE'
    )
    
    # Commande list
    list_parser = subparsers.add_parser(
        'list',
        help='Lister les ressources',
        description='Liste les ressources disponibles pour un provider'
    )
    list_parser.add_argument(
        '--provider',
        type=str,
        required=True,
        choices=[p.value for p in ProviderType],
        help='Type de provider'
    )
    list_parser.add_argument(
        '--resource-type',
        type=str,
        required=True,
        choices=[r.value for r in ResourceType],
        help='Type de ressource'
    )
    list_parser.add_argument(
        '--format',
        type=str,
        choices=['json', 'table'],
        default='table',
        help='Format de sortie'
    )
    
    # Commande run
    run_parser = subparsers.add_parser(
        'run',
        help='Exécuter une action de chaos',
        description='Exécute une action de chaos sur une ressource'
    )
    run_parser.add_argument(
        '--provider',
        type=str,
        required=True,
        choices=[p.value for p in ProviderType],
        help='Type de provider'
    )
    run_parser.add_argument(
        '--resource',
        type=str,
        required=True,
        help='Identifiant de la ressource'
    )
    run_parser.add_argument(
        '--resource-type',
        type=str,
        required=True,
        choices=[r.value for r in ResourceType],
        help='Type de ressource'
    )
    run_parser.add_argument(
        '--action',
        type=str,
        required=True,
        choices=[a.value for a in ChaosAction],
        help='Action à exécuter'
    )
    run_parser.add_argument(
        '--region',
        type=str,
        help='Région (optionnel)'
    )
    run_parser.add_argument(
        '--namespace',
        type=str,
        help='Namespace (pour Kubernetes)'
    )
    run_parser.add_argument(
        '--parameters',
        type=str,
        help='Paramètres additionnels en JSON'
    )
    
    # Commande experiment
    experiment_parser = subparsers.add_parser(
        'experiment',
        help='Exécuter une expérience de chaos',
        description='Exécute une expérience de chaos complète'
    )
    experiment_parser.add_argument(
        '--provider',
        type=str,
        required=True,
        choices=[p.value for p in ProviderType],
        help='Type de provider'
    )
    experiment_parser.add_argument(
        '--resources',
        type=str,
        required=True,
        help='Liste des ressources (séparées par des virgules)'
    )
    experiment_parser.add_argument(
        '--resource-type',
        type=str,
        required=True,
        choices=[r.value for r in ResourceType],
        help='Type de ressource'
    )
    experiment_parser.add_argument(
        '--actions',
        type=str,
        required=True,
        help='Liste des actions (séparées par des virgules)'
    )
    experiment_parser.add_argument(
        '--duration',
        type=int,
        help='Durée en secondes'
    )
    experiment_parser.add_argument(
        '--region',
        type=str,
        help='Région (optionnel)'
    )
    experiment_parser.add_argument(
        '--namespace',
        type=str,
        help='Namespace (pour Kubernetes)'
    )
    
    return parser.parse_args()


async def handle_list(args: argparse.Namespace) -> int:
    """Gère la commande list."""
    logger = setup_logging(args.verbose)
    
    try:
        # Charger la configuration du provider
        provider_type = ProviderType(args.provider)
        config = ProviderConfig(
            provider_type=provider_type,
            credentials={}  # À charger depuis les variables d'environnement
        )
        
        provider = create_provider(provider_type, config)
        await provider.initialize()
        
        resource_type = ResourceType(args.resource_type)
        resources = await provider.list_resources(resource_type)
        
        if args.format == 'json':
            print(json.dumps([
                {
                    'resource_id': r.resource_id,
                    'region': r.region,
                    'namespace': r.namespace
                }
                for r in resources
            ], indent=2))
        else:
            print(f"\nRessources trouvées: {len(resources)}")
            for resource in resources:
                print(f"  - {resource.resource_id} (region: {resource.region or 'N/A'})")
        
        await provider.cleanup()
        return 0
    except Exception as e:
        logger.error(f"Erreur: {e}", exc_info=args.verbose)
        return 1


async def handle_run(args: argparse.Namespace) -> int:
    """Gère la commande run."""
    logger = setup_logging(args.verbose)
    
    try:
        provider_type = ProviderType(args.provider)
        resource_type = ResourceType(args.resource_type)
        action = ChaosAction(args.action)
        
        resource = ResourceIdentifier(
            provider=provider_type,
            resource_type=resource_type,
            resource_id=args.resource,
            region=args.region,
            namespace=args.namespace
        )
        
        parameters = {}
        if args.parameters:
            parameters = json.loads(args.parameters)
        
        config = ProviderConfig(
            provider_type=provider_type,
            credentials={}
        )
        
        provider = create_provider(provider_type, config)
        await provider.initialize()
        
        success = await provider.execute_action(resource, action, parameters)
        
        if success:
            print(f"Action {action.value} exécutée avec succès sur {args.resource}")
        else:
            print(f"Échec de l'action {action.value} sur {args.resource}", file=sys.stderr)
            return 1
        
        await provider.cleanup()
        return 0
    except Exception as e:
        logger.error(f"Erreur: {e}", exc_info=args.verbose)
        return 1


async def handle_experiment(args: argparse.Namespace) -> int:
    """Gère la commande experiment."""
    logger = setup_logging(args.verbose)
    
    try:
        provider_type = ProviderType(args.provider)
        resource_type = ResourceType(args.resource_type)
        
        # Parser les ressources
        resource_ids = [r.strip() for r in args.resources.split(',')]
        resources = [
            ResourceIdentifier(
                provider=provider_type,
                resource_type=resource_type,
                resource_id=rid,
                region=args.region,
                namespace=args.namespace
            )
            for rid in resource_ids
        ]
        
        # Parser les actions
        actions = [ChaosAction(a.strip()) for a in args.actions.split(',')]
        
        experiment = ChaosExperiment(
            experiment_id=str(uuid.uuid4()),
            name=f"Experiment-{datetime.utcnow().isoformat()}",
            provider=provider_type,
            resources=resources,
            actions=actions,
            duration=args.duration
        )
        
        config = ProviderConfig(
            provider_type=provider_type,
            credentials={}
        )
        
        provider = create_provider(provider_type, config)
        await provider.initialize()
        
        result = await provider.run_experiment(experiment)
        
        print(f"\nExpérience {result.experiment_id}:")
        print(f"  Statut: {result.status.value}")
        print(f"  Succès: {result.success}")
        if result.error_message:
            print(f"  Erreur: {result.error_message}")
        print(f"  Ressources affectées: {len(result.affected_resources)}")
        
        await provider.cleanup()
        return 0 if result.success else 1
    except Exception as e:
        logger.error(f"Erreur: {e}", exc_info=args.verbose)
        return 1


async def main() -> int:
    """Point d'entrée principal."""
    args = parse_arguments()
    
    if not args.command:
        print("Erreur: Une commande est requise. Utilisez --help pour voir les options.", file=sys.stderr)
        return 1
    
    handlers = {
        'list': handle_list,
        'run': handle_run,
        'experiment': handle_experiment,
    }
    
    handler = handlers.get(args.command)
    if not handler:
        print(f"Erreur: Commande '{args.command}' non reconnue", file=sys.stderr)
        return 1
    
    try:
        return await handler(args)
    except KeyboardInterrupt:
        print("\nInterruption par l'utilisateur", file=sys.stderr)
        return 130
    except Exception as e:
        if args.verbose:
            import traceback
            traceback.print_exc()
        print(f"Erreur inattendue: {e}", file=sys.stderr)
        return 1


def cli_main():
    """Point d'entrée pour la CLI."""
    sys.exit(asyncio.run(main()))


if __name__ == '__main__':
    cli_main()

