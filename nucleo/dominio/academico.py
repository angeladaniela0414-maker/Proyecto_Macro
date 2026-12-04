"""Objetos académicos: TipoEspacio, Materia y Paralelo.

Materia y Paralelo son dataclasses `frozen`: una vez registradas no cambian
durante la generación, así nadie puede alterarlas "por accidente" y además
pueden usarse como claves de diccionarios o en conjuntos.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from nucleo.dominio.excepciones import DatoInvalidoError


class TipoEspacio(Enum):
    """Tipo de espacio que necesita una materia o que ofrece un aula."""

    AULA = "Aula"
    LABORATORIO = "Laboratorio"
    LABORATORIO_REDES = "Laboratorio_redes"
    VIRTUAL = "Aula_virtual"

    @classmethod
    def desde_texto(cls, texto: str) -> TipoEspacio:
        for tipo in cls:
            if tipo.value.lower() == texto.strip().lower():
                return tipo
        raise DatoInvalidoError(f"Tipo de espacio no válido: {texto!r}")


@dataclass(frozen=True)
class Materia:
    codigo: str
    nombre: str
    semestre: int
    horas_semana: int
    tipo_espacio: TipoEspacio = TipoEspacio.AULA
    area: str = ""

    def __post_init__(self) -> None:
        if not self.codigo.strip():
            raise DatoInvalidoError("La materia necesita un código.")
        if not self.nombre.strip():
            raise DatoInvalidoError("La materia necesita un nombre.")
        if self.semestre < 1:
            raise DatoInvalidoError("El semestre debe ser 1 o mayor.")
        if not 1 <= self.horas_semana <= 20:
            raise DatoInvalidoError("Las horas por semana deben estar entre 1 y 20.")
        if not isinstance(self.tipo_espacio, TipoEspacio):
            raise DatoInvalidoError("tipo_espacio debe ser un TipoEspacio.")

    @property
    def requiere_laboratorio(self) -> bool:
        return self.tipo_espacio in (TipoEspacio.LABORATORIO, TipoEspacio.LABORATORIO_REDES)

    def __str__(self) -> str:
        return f"{self.codigo} {self.nombre}"


@dataclass(frozen=True)
class Paralelo:
    """Grupo de estudiantes de un semestre, por ejemplo '1A'."""

    semestre: int
    letra: str
    estudiantes: int = 40

    def __post_init__(self) -> None:
        if self.semestre < 1:
            raise DatoInvalidoError("El semestre debe ser 1 o mayor.")
        if len(self.letra) != 1 or not self.letra.isalpha() or not self.letra.isupper():
            raise DatoInvalidoError("La letra del paralelo debe ser una sola mayúscula (A, B, C...).")
        if self.estudiantes < 1:
            raise DatoInvalidoError("El paralelo debe tener al menos un estudiante.")

    @property
    def codigo(self) -> str:
        return f"{self.semestre}{self.letra}"

    @classmethod
    def desde_codigo(cls, codigo: str, estudiantes: int = 40) -> Paralelo:
        """'2B' -> Paralelo(semestre=2, letra='B')."""
        codigo = codigo.strip().upper()
        if len(codigo) < 2 or not codigo[:-1].isdigit():
            raise DatoInvalidoError(f"Código de paralelo no válido: {codigo!r}")
        return cls(int(codigo[:-1]), codigo[-1], estudiantes)

    def __str__(self) -> str:
        return self.codigo
