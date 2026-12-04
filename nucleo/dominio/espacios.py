"""Jerarquía de espacios físicos y virtuales (herencia + polimorfismo).

Cada subclase responde a `admite(materia)` a su manera. Así, en lugar de un
`if tipo == 'Laboratorio' ... elif ...` repartido por el código, cada espacio
sabe qué materias acepta (polimorfismo) y agregar un tipo nuevo no obliga a
modificar el generador (OCP).
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from nucleo.dominio.academico import Materia, TipoEspacio
from nucleo.dominio.excepciones import DatoInvalidoError


class Espacio(ABC):
    """Clase abstracta: no existe un 'espacio' genérico, siempre es de un tipo."""

    def __init__(self, id_espacio: int, nombre: str, capacidad: int, disponible: bool = True) -> None:
        if not nombre.strip():
            raise DatoInvalidoError("El espacio necesita un nombre.")
        if capacidad < 1:
            raise DatoInvalidoError("La capacidad debe ser mayor que cero.")
        # Atributos "privados" (convención _): solo se leen con propiedades.
        self._id = id_espacio
        self._nombre = nombre.strip()
        self._capacidad = capacidad
        self._disponible = disponible

    # ---- propiedades de solo lectura (encapsulamiento) ----
    @property
    def id(self) -> int:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def capacidad(self) -> int:
        return self._capacidad

    @property
    def disponible(self) -> bool:
        return self._disponible

    def deshabilitar(self) -> None:
        """Por ejemplo, un aula en mantenimiento."""
        self._disponible = False

    def habilitar(self) -> None:
        self._disponible = True

    # ---- comportamiento que cada subclase define ----
    @property
    @abstractmethod
    def tipo(self) -> TipoEspacio: ...

    @abstractmethod
    def admite(self, materia: Materia) -> bool:
        """¿Se puede dictar esta materia en este espacio?"""

    @property
    def es_fisico(self) -> bool:
        """Un espacio físico no puede tener dos clases a la vez."""
        return True

    @property
    def es_laboratorio(self) -> bool:
        return False

    # Dos espacios son iguales si tienen el mismo id (identidad de entidad).
    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Espacio) and otro._id == self._id

    def __hash__(self) -> int:
        return hash(("espacio", self._id))

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self._id}, nombre={self._nombre!r})"

    def __str__(self) -> str:
        return self._nombre


class Aula(Espacio):
    @property
    def tipo(self) -> TipoEspacio:
        return TipoEspacio.AULA

    def admite(self, materia: Materia) -> bool:
        return materia.tipo_espacio is TipoEspacio.AULA


class Laboratorio(Espacio):
    """Regla de negocio: las materias de laboratorio solo van en laboratorios."""

    @property
    def tipo(self) -> TipoEspacio:
        return TipoEspacio.LABORATORIO

    @property
    def es_laboratorio(self) -> bool:
        return True

    def admite(self, materia: Materia) -> bool:
        return materia.tipo_espacio is TipoEspacio.LABORATORIO


class LaboratorioRedes(Laboratorio):
    """Un laboratorio de redes sirve para redes y también para laboratorio común.

    LSP: puede usarse donde se espere un Laboratorio porque admite todo lo que
    un Laboratorio admite (y algo más); nunca rompe lo que el cliente espera.
    """

    @property
    def tipo(self) -> TipoEspacio:
        return TipoEspacio.LABORATORIO_REDES

    def admite(self, materia: Materia) -> bool:
        return super().admite(materia) or materia.tipo_espacio is TipoEspacio.LABORATORIO_REDES


class AulaVirtual(Espacio):
    """Clases en línea: no ocupa un lugar físico, así que no genera choques de aula."""

    def __init__(self, id_espacio: int = 0, nombre: str = "Aula virtual",
                 capacidad: int = 1000, disponible: bool = True) -> None:
        super().__init__(id_espacio, nombre, capacidad, disponible)

    @property
    def tipo(self) -> TipoEspacio:
        return TipoEspacio.VIRTUAL

    @property
    def es_fisico(self) -> bool:
        return False

    def admite(self, materia: Materia) -> bool:
        return materia.tipo_espacio is TipoEspacio.VIRTUAL


# Tabla tipo -> clase. Agregar un tipo nuevo = agregar una línea (OCP).
_CLASES_POR_TIPO: dict[TipoEspacio, type[Espacio]] = {
    TipoEspacio.AULA: Aula,
    TipoEspacio.LABORATORIO: Laboratorio,
    TipoEspacio.LABORATORIO_REDES: LaboratorioRedes,
    TipoEspacio.VIRTUAL: AulaVirtual,
}


def crear_espacio(tipo: TipoEspacio | str, id_espacio: int, nombre: str,
                  capacidad: int, disponible: bool = True) -> Espacio:
    """Crea la subclase correcta según el tipo (usado al leer de la BD o del JSON)."""
    tipo_valido = tipo if isinstance(tipo, TipoEspacio) else TipoEspacio.desde_texto(tipo)
    return _CLASES_POR_TIPO[tipo_valido](id_espacio, nombre, capacidad, disponible)
