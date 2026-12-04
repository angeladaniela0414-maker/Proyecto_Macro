"""ClaseAsignada: una sesión concreta del horario.

Es inmutable (frozen). "Mover" una clase no la modifica: crea una clase nueva
con otra franja (`mover_a`). Esto hace muy fácil deshacer cambios (Command):
basta con volver a poner el objeto anterior.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

from nucleo.dominio.academico import Materia, Paralelo
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.excepciones import DatoInvalidoError
from nucleo.dominio.tiempo import FranjaHoraria
from nucleo.dominio.usuarios import Docente


@dataclass(frozen=True)
class ClaseAsignada:
    materia: Materia
    paralelo: Paralelo
    docente: Docente
    espacio: Espacio
    franja: FranjaHoraria

    def __post_init__(self) -> None:
        # Invariante: un paralelo solo recibe materias de su propio semestre.
        if self.materia.semestre != self.paralelo.semestre:
            raise DatoInvalidoError(
                f"{self.materia.nombre} es de {self.materia.semestre}° semestre, "
                f"no puede asignarse al paralelo {self.paralelo.codigo}."
            )

    @property
    def duracion_horas(self) -> float:
        return self.franja.duracion_horas

    def se_cruza_con(self, otra: ClaseAsignada) -> bool:
        return self.franja.se_cruza_con(otra.franja)

    def mover_a(self, franja: FranjaHoraria, espacio: Espacio | None = None) -> ClaseAsignada:
        """Devuelve una copia en otra franja (y opcionalmente otro espacio)."""
        return replace(self, franja=franja, espacio=espacio or self.espacio)

    @property
    def clave_orden(self) -> tuple:
        return (*self.franja.clave_orden, self.paralelo.codigo)

    def __str__(self) -> str:
        return (f"{self.franja} | {self.paralelo} | {self.materia.nombre} | "
                f"{self.docente.nombre} | {self.espacio.nombre}")
