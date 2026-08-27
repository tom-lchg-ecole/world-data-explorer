"""Erreurs explicites du package crud."""


class CrudError(RuntimeError):
    """Erreur attendue et presentable a l'utilisateur."""


class ConfigurationError(CrudError):
    """La configuration d'environnement est absente ou invalide."""


class DatabaseConnectionError(CrudError):
    """MongoDB ne peut pas etre joint."""


class DatabaseOperationError(CrudError):
    """MongoDB a refuse ou interrompu une operation."""


class CountryValidationError(CrudError, ValueError):
    """Les donnees d'un pays ne respectent pas le modele."""


class CountryAlreadyExistsError(CrudError):
    """Le code pays existe deja."""


class CountryNotFoundError(CrudError):
    """Le code pays demande n'existe pas."""


class CountryHasObservationsError(CrudError):
    """La suppression laisserait des observations orphelines."""
