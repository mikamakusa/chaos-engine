# CLI Tool - Outil en ligne de commande Python

Outil en ligne de commande Python utilisant `argparse` pour gérer les arguments et sous-commandes.

## Installation

Aucune dépendance externe requise (utilise uniquement la bibliothèque standard Python).

```bash
# Rendre le script exécutable
chmod +x cli_tool.py

# Ou exécuter directement avec Python
python3 cli_tool.py --help
```

## Utilisation

### Aide générale

```bash
python3 cli_tool.py --help
```

### Commandes disponibles

#### 1. Scan

Effectue un scan sur une cible avec des ports spécifiés.

```bash
# Scan basique
python3 cli_tool.py scan --target 192.168.1.1

# Scan avec ports personnalisés
python3 cli_tool.py scan --target example.com --ports 80,443,8080,22

# Scan avec timeout personnalisé
python3 cli_tool.py scan --target 192.168.1.1 --ports 80,443 --timeout 10

# Mode verbeux
python3 cli_tool.py scan --target 192.168.1.1 --verbose
```

#### 2. Analyze

Analyse un fichier et affiche des statistiques.

```bash
# Analyse basique
python3 cli_tool.py analyze --file data.txt

# Analyse avec format de sortie
python3 cli_tool.py analyze --file data.txt --format json

# Mode verbeux
python3 cli_tool.py analyze --file data.txt --verbose
```

#### 3. List

Liste des éléments selon les critères spécifiés.

```bash
# Liste basique
python3 cli_tool.py list

# Liste avec type spécifique
python3 cli_tool.py list --type active

# Liste avec limite
python3 cli_tool.py list --type all --limit 20

# Mode verbeux
python3 cli_tool.py list --verbose
```

### Options globales

- `-v, --verbose`: Mode verbeux (affiche plus d'informations)
- `--version`: Affiche la version
- `-h, --help`: Affiche l'aide

## Structure du code

Le code suit les principes suivants:

- **Programmation fonctionnelle**: Utilisation de fonctions pures pour la logique métier
- **Gestion d'erreurs**: Vérifications en début de fonction (clauses de garde)
- **Type hints**: Indications de type pour toutes les signatures de fonctions
- **Modularité**: Séparation claire entre parsing, routage et logique métier

## Extension

Pour ajouter une nouvelle commande:

1. Ajouter un nouveau parser dans `parse_arguments()`:
```python
new_parser = subparsers.add_parser('new_command', help='Description')
new_parser.add_argument('--option', type=str, help='Description')
```

2. Créer une fonction handler:
```python
def handle_new_command(args: argparse.Namespace) -> int:
    # Logique de la commande
    return 0
```

3. Ajouter le handler dans le dictionnaire `handlers` de `main()`:
```python
handlers = {
    # ...
    'new_command': handle_new_command,
}
```

## Exemples d'exécution

```bash
# Afficher la version
python3 cli_tool.py --version

# Aide pour une commande spécifique
python3 cli_tool.py scan --help
python3 cli_tool.py analyze --help
python3 cli_tool.py list --help
```

