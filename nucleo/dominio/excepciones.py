"""Excepciones propias del dominio.

Tener excepciones con nombre propio permite que la API las traduzca a códigos
HTTP (400, 403, 404, 409) sin que el dominio sepa nada de HTTP.
"""


class ErrorDominio(Exception):
    """Base de todos los errores de negocio."""


class DatoInvalidoError(ErrorDominio, ValueError):
    """Se intentó crear un objeto con datos que lo dejarían en estado inválido."""


class ChoqueHorarioError(ErrorDominio):
    """Una clase no se puede asignar porque viola una regla del horario."""


class ElementoNoEncontradoError(ErrorDominio, LookupError):
    """Se buscó un elemento (materia, docente, aula...) que no existe."""


class PermisoDenegadoError(ErrorDominio):
    """El usuario no tiene permiso para realizar la acción."""
