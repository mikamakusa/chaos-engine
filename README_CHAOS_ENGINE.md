# Chaos Engine - Solution de Chaos Engineering Multi-Providers

Solution complète de chaos engineering supportant plusieurs providers cloud, Kubernetes et infrastructures on-premise.

## 🚀 Fonctionnalités

- **Multi-providers** : AWS, Azure, Google Cloud, DigitalOcean, Outscale
- **Kubernetes** : Support complet pour les clusters Kubernetes
- **On-premise** : VMware vSphere et Hyper-V
- **Interfaces multiples** : CLI, API REST, Interface graphique
- **Actions de chaos** : Terminate, Stop, Restart, Network latency, CPU/Memory stress, etc.

## 📋 Prérequis

- Python 3.9+
- Accès aux providers cloud/infrastructure configurés
- Credentials appropriés pour chaque provider

## 🔧 Installation

```bash
# Cloner le repository
git clone <repository-url>
cd chaos-engine

# Installer les dépendances
pip install -r requirements.txt

# Ou installer avec setup.py
pip install -e .
```

### Installation sélective

```bash
# Installer uniquement pour AWS
pip install -e ".[aws]"

# Installer pour plusieurs providers
pip install -e ".[aws,azure,kubernetes]"

# Installer tout
pip install -e ".[all]"
```

## 🔐 Configuration

### Variables d'environnement

Les credentials sont chargés depuis les variables d'environnement :

#### AWS
```bash
export CHAOS_AWS_ACCESS_KEY_ID=your_access_key
export CHAOS_AWS_SECRET_ACCESS_KEY=your_secret_key
export CHAOS_AWS_REGION=us-east-1
```

#### Azure
```bash
export CHAOS_AZURE_SUBSCRIPTION_ID=your_subscription_id
export CHAOS_AZURE_TENANT_ID=your_tenant_id
export CHAOS_AZURE_CLIENT_ID=your_client_id
export CHAOS_AZURE_CLIENT_SECRET=your_client_secret
```

#### Google Cloud
```bash
export CHAOS_GOOGLE_CLOUD_PROJECT_ID=your_project_id
export CHAOS_GOOGLE_CLOUD_ZONE=us-central1-a
# Ou utiliser un fichier de clé de compte de service
export CHAOS_GOOGLE_CLOUD_SERVICE_ACCOUNT_KEY='{"type": "service_account", ...}'
```

#### Kubernetes
```bash
export CHAOS_KUBERNETES_KUBECONFIG=/path/to/kubeconfig
# Ou pour in-cluster
export CHAOS_KUBERNETES_IN_CLUSTER=true
```

#### VMware
```bash
export CHAOS_VMWARE_HOST=vcenter.example.com
export CHAOS_VMWARE_USERNAME=admin
export CHAOS_VMWARE_PASSWORD=password
export CHAOS_VMWARE_PORT=443
```

#### Hyper-V
```bash
export CHAOS_HYPERV_HOST=localhost  # ou adresse distante
export CHAOS_HYPERV_USERNAME=admin
export CHAOS_HYPERV_PASSWORD=password
export CHAOS_HYPERV_USE_WINRM=false  # true pour connexion distante
```

## 💻 Utilisation

### Interface en ligne de commande (CLI)

#### Lister les ressources

```bash
# Lister les VMs AWS
chaos-engine list --provider aws --resource-type vm

# Lister les pods Kubernetes
chaos-engine list --provider kubernetes --resource-type pod --format json
```

#### Exécuter une action

```bash
# Arrêter une VM AWS
chaos-engine run \
  --provider aws \
  --resource-type vm \
  --resource i-1234567890abcdef0 \
  --action stop \
  --region us-east-1

# Terminer un pod Kubernetes
chaos-engine run \
  --provider kubernetes \
  --resource-type pod \
  --resource my-pod \
  --action terminate \
  --namespace default
```

#### Créer et exécuter une expérience

```bash
chaos-engine experiment \
  --provider aws \
  --resource-type vm \
  --resources i-1234567890abcdef0,i-0987654321fedcba0 \
  --actions stop,restart \
  --duration 300 \
  --region us-east-1
```

### API REST

#### Démarrer le serveur API

```bash
python -m chaos_engine.api
# Ou avec uvicorn directement
uvicorn chaos_engine.api:app --host 0.0.0.0 --port 8000
```

L'API sera disponible sur `http://localhost:8000`

#### Documentation interactive

- Swagger UI : `http://localhost:8000/docs`
- ReDoc : `http://localhost:8000/redoc`

#### Exemples d'utilisation de l'API

```bash
# Lister les providers
curl http://localhost:8000/api/v1/providers

# Lister les ressources
curl -X POST http://localhost:8000/api/v1/resources/list \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "aws",
    "resource_type": "vm"
  }'

# Exécuter une action
curl -X POST http://localhost:8000/api/v1/actions/execute \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "aws",
    "resource": {
      "provider": "aws",
      "resource_type": "vm",
      "resource_id": "i-1234567890abcdef0",
      "region": "us-east-1"
    },
    "action": "stop"
  }'

# Créer une expérience
curl -X POST http://localhost:8000/api/v1/experiments \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test Experiment",
    "provider": "aws",
    "resources": [{
      "provider": "aws",
      "resource_type": "vm",
      "resource_id": "i-1234567890abcdef0",
      "region": "us-east-1"
    }],
    "actions": ["stop"],
    "duration": 300
  }'
```

### Interface graphique

#### Démarrer l'interface graphique

```bash
streamlit run chaos_engine/gui.py
```

L'interface sera disponible sur `http://localhost:8501`

#### Fonctionnalités de l'interface

- **Dashboard** : Vue d'ensemble des expériences
- **Ressources** : Liste et gestion des ressources
- **Actions** : Exécution d'actions de chaos
- **Expériences** : Création et gestion d'expériences
- **Configuration** : Paramètres et informations

## 🏗️ Architecture

```
chaos_engine/
├── __init__.py          # Exports principaux
├── types/               # Types et modèles de données
├── providers/          # Implémentations des providers
│   ├── base.py         # Interface de base
│   ├── aws.py
│   ├── azure.py
│   ├── google_cloud.py
│   ├── digitalocean.py
│   ├── outscale.py
│   ├── kubernetes.py
│   ├── vmware.py
│   └── hyperv.py
├── config/             # Configuration
├── utils/              # Utilitaires
├── cli.py              # Interface en ligne de commande
├── api.py              # API REST
└── gui.py              # Interface graphique
```

## 🔒 Sécurité

- **Credentials** : Stockez les credentials dans des variables d'environnement ou un gestionnaire de secrets
- **SSL/TLS** : Activez la vérification SSL par défaut
- **Validation** : Toutes les entrées sont validées avec Pydantic
- **Isolation** : Chaque provider est isolé et ne partage pas d'état

## 📝 Exemples

Voir le répertoire `examples/` pour des exemples d'utilisation avancés.

## 🤝 Contribution

Les contributions sont les bienvenues ! Veuillez lire le guide de contribution avant de soumettre une PR.

## 📄 Licence

MIT License

## 🆘 Support

Pour toute question ou problème, ouvrez une issue sur GitHub.

