"""
Fonctions utilitaires pour le chaos engineering.
"""

import asyncio
import logging
from typing import Any, Callable, Optional
from datetime import datetime, timedelta


def setup_logging(verbose: bool = False) -> logging.Logger:
    """
    Configure le logging.
    
    Args:
        verbose: Active le mode verbeux
        
    Returns:
        Logger configuré
    """
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    return logging.getLogger('chaos_engine')


async def retry_async(
    func: Callable,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: tuple = (Exception,)
) -> Any:
    """
    Réessaie une fonction asynchrone en cas d'échec.
    
    Args:
        func: Fonction asynchrone à exécuter
        max_retries: Nombre maximum de tentatives
        delay: Délai initial entre les tentatives
        backoff: Facteur de backoff exponentiel
        exceptions: Types d'exceptions à capturer
        
    Returns:
        Résultat de la fonction
        
    Raises:
        Exception: Si toutes les tentatives échouent
    """
    last_exception = None
    current_delay = delay
    
    for attempt in range(max_retries):
        try:
            return await func()
        except exceptions as e:
            last_exception = e
            if attempt < max_retries - 1:
                await asyncio.sleep(current_delay)
                current_delay *= backoff
            else:
                raise last_exception
    
    raise last_exception


def validate_resource_id(resource_id: str) -> bool:
    """
    Valide le format d'un identifiant de ressource.
    
    Args:
        resource_id: Identifiant à valider
        
    Returns:
        True si l'identifiant est valide
    """
    if not resource_id or not isinstance(resource_id, str):
        return False
    if len(resource_id.strip()) == 0:
        return False
    return True


def format_duration(seconds: Optional[int]) -> str:
    """
    Formate une durée en secondes en chaîne lisible.
    
    Args:
        seconds: Durée en secondes (None = permanent)
        
    Returns:
        Chaîne formatée
    """
    if seconds is None:
        return "permanent"
    
    if seconds < 60:
        return f"{seconds}s"
    elif seconds < 3600:
        minutes = seconds // 60
        secs = seconds % 60
        return f"{minutes}m {secs}s" if secs > 0 else f"{minutes}m"
    else:
        hours = seconds // 3600
        minutes = (seconds % 3600) // 60
        return f"{hours}h {minutes}m"


def calculate_end_time(start_time: datetime, duration: Optional[int]) -> Optional[datetime]:
    """
    Calcule l'heure de fin d'une expérience.
    
    Args:
        start_time: Heure de début
        duration: Durée en secondes (None = permanent)
        
    Returns:
        Heure de fin ou None si permanent
    """
    if duration is None:
        return None
    return start_time + timedelta(seconds=duration)


def sanitize_resource_name(name: str) -> str:
    """
    Nettoie un nom de ressource pour éviter les caractères problématiques.
    
    Args:
        name: Nom à nettoyer
        
    Returns:
        Nom nettoyé
    """
    # Supprime les caractères non alphanumériques sauf - et _
    import re
    return re.sub(r'[^a-zA-Z0-9_-]', '-', name)

