#!/usr/bin/env python3
"""
CLI Tool - Outil en ligne de commande avec argparse
"""

import argparse
import sys
from typing import Optional


def parse_arguments() -> argparse.Namespace:
    """
    Parse les arguments de la ligne de commande.
    
    Returns:
        argparse.Namespace: Les arguments parsés
    """
    parser = argparse.ArgumentParser(
        prog='cli_tool',
        description='Outil en ligne de commande avec argparse',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation:
  %(prog)s scan --target 192.168.1.1 --ports 80,443,8080
  %(prog)s analyze --file data.txt --verbose
  %(prog)s --version
        """
    )
    
    # Arguments globaux
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Mode verbeux (affiche plus d\'informations)'
    )
    
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 1.0.0'
    )
    
    # Sous-commandes
    subparsers = parser.add_subparsers(
        dest='command',
        help='Commandes disponibles',
        metavar='COMMANDE'
    )
    
    # Commande scan
    scan_parser = subparsers.add_parser(
        'scan',
        help='Effectuer un scan',
        description='Effectue un scan sur une cible'
    )
    scan_parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Mode verbeux (affiche plus d\'informations)'
    )
    scan_parser.add_argument(
        '--target',
        type=str,
        required=True,
        help='Adresse IP ou hostname à scanner'
    )
    scan_parser.add_argument(
        '--ports',
        type=str,
        default='80,443',
        help='Ports à scanner (séparés par des virgules, défaut: 80,443)'
    )
    scan_parser.add_argument(
        '--timeout',
        type=int,
        default=5,
        help='Timeout en secondes (défaut: 5)'
    )
    
    # Commande analyze
    analyze_parser = subparsers.add_parser(
        'analyze',
        help='Analyser un fichier',
        description='Analyse un fichier et affiche des statistiques'
    )
    analyze_parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Mode verbeux (affiche plus d\'informations)'
    )
    analyze_parser.add_argument(
        '--file',
        type=str,
        required=True,
        help='Chemin vers le fichier à analyser'
    )
    analyze_parser.add_argument(
        '--format',
        type=str,
        choices=['json', 'yaml', 'text'],
        default='text',
        help='Format de sortie (défaut: text)'
    )
    
    # Commande list
    list_parser = subparsers.add_parser(
        'list',
        help='Lister des éléments',
        description='Liste des éléments selon les critères spécifiés'
    )
    list_parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Mode verbeux (affiche plus d\'informations)'
    )
    list_parser.add_argument(
        '--type',
        type=str,
        choices=['all', 'active', 'inactive'],
        default='all',
        help='Type d\'éléments à lister (défaut: all)'
    )
    list_parser.add_argument(
        '--limit',
        type=int,
        default=10,
        help='Nombre maximum d\'éléments à afficher (défaut: 10)'
    )
    
    return parser.parse_args()


def handle_scan(args: argparse.Namespace) -> int:
    """
    Gère la commande scan.
    
    Args:
        args: Arguments parsés
        
    Returns:
        int: Code de sortie (0 pour succès, autre pour erreur)
    """
    if not args.target:
        print("Erreur: --target est requis", file=sys.stderr)
        return 1
    
    verbose = getattr(args, 'verbose', False)
    if verbose:
        print(f"[VERBOSE] Démarrage du scan de {args.target}")
    
    # Parse les ports
    try:
        ports = [int(p.strip()) for p in args.ports.split(',')]
    except ValueError:
        print(f"Erreur: Format de ports invalide: {args.ports}", file=sys.stderr)
        return 1
    
    print(f"Scan de {args.target} sur les ports {ports}")
    print(f"Timeout: {args.timeout}s")
    
    # Ici, vous ajouteriez la logique de scan réelle
    # Exemple: result = perform_scan(args.target, ports, args.timeout)
    
    if verbose:
        print("[VERBOSE] Scan terminé")
    
    return 0


def handle_analyze(args: argparse.Namespace) -> int:
    """
    Gère la commande analyze.
    
    Args:
        args: Arguments parsés
        
    Returns:
        int: Code de sortie (0 pour succès, autre pour erreur)
    """
    import os
    
    if not os.path.exists(args.file):
        print(f"Erreur: Le fichier {args.file} n'existe pas", file=sys.stderr)
        return 1
    
    verbose = getattr(args, 'verbose', False)
    if verbose:
        print(f"[VERBOSE] Analyse du fichier: {args.file}")
    
    try:
        with open(args.file, 'r', encoding='utf-8') as f:
            content = f.read()
            file_size = len(content)
            line_count = len(content.splitlines())
            
        print(f"Analyse de {args.file}:")
        print(f"  Taille: {file_size} octets")
        print(f"  Lignes: {line_count}")
        print(f"  Format de sortie: {args.format}")
        
        # Ici, vous ajouteriez la logique d'analyse réelle
        
    except Exception as e:
        print(f"Erreur lors de l'analyse: {e}", file=sys.stderr)
        return 1
    
    return 0


def handle_list(args: argparse.Namespace) -> int:
    """
    Gère la commande list.
    
    Args:
        args: Arguments parsés
        
    Returns:
        int: Code de sortie (0 pour succès, autre pour erreur)
    """
    verbose = getattr(args, 'verbose', False)
    if verbose:
        print(f"[VERBOSE] Liste des éléments de type: {args.type}")
    
    print(f"Affichage de {args.limit} éléments de type '{args.type}'")
    
    # Ici, vous ajouteriez la logique de liste réelle
    # Exemple: items = get_items(args.type, args.limit)
    
    return 0


def main() -> int:
    """
    Point d'entrée principal de l'application CLI.
    
    Returns:
        int: Code de sortie (0 pour succès, autre pour erreur)
    """
    args = parse_arguments()
    
    # Vérifier qu'une commande a été fournie
    if not args.command:
        print("Erreur: Une commande est requise. Utilisez --help pour voir les options.", file=sys.stderr)
        return 1
    
    # Router vers la fonction appropriée
    handlers = {
        'scan': handle_scan,
        'analyze': handle_analyze,
        'list': handle_list,
    }
    
    handler = handlers.get(args.command)
    if not handler:
        print(f"Erreur: Commande '{args.command}' non reconnue", file=sys.stderr)
        return 1
    
    try:
        return handler(args)
    except KeyboardInterrupt:
        print("\nInterruption par l'utilisateur", file=sys.stderr)
        return 130
    except Exception as e:
        verbose = getattr(args, 'verbose', False)
        if verbose:
            import traceback
            traceback.print_exc()
        print(f"Erreur inattendue: {e}", file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())

