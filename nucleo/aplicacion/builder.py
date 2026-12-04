from __future__ import annotations
from typing import Iterable, Sequence

from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.excepciones import ChoqueHorarioError, DatoInvalidoError
from nucleo.dominio.horario import Horario
from nucleo.dominio.reglas import ReglaHorario, crear_cadena_reglas


class HorarioBuilder:
    def __init__(self, periodo: str) -> None:
        if not periodo.strip():
            raise DatoInvalidoError("El período no puede estar vacío.")
        self._periodo = periodo.strip()
        self._validador: ReglaHorario = crear_cadena_reglas()
        self._semestre: int | None = None
        self._clases: list[ClaseAsignada] = []

    def con_validador(self, validador: ReglaHorario) -> HorarioBuilder:
        self._validador = validador
        return self
    def solo_semestre(self, semestre: int) -> HorarioBuilder:
        """A partir de aquí solo se aceptan clases de este semestre."""
        self._semestre = semestre
        return self
    def con_clases_base(self, clases: Iterable[ClaseAsignada]) -> HorarioBuilder:
        """Clases que se conservan (p. ej. de otros semestres ya generados)."""
        for clase in clases:
            self._validador.validar(clase, self._clases)
            self._clases.append(clase)
        return self
    def primer_error(self, clase: ClaseAsignada,
                     tentativas: Sequence[ClaseAsignada] = ()) -> str | None:
        if self._semestre is not None and clase.paralelo.semestre != self._semestre:
            return f"Este horario solo acepta clases de {self._semestre}° semestre."
        existentes = self._clases if not tentativas else [*self._clases, *tentativas]
        return self._validador.primer_error(clase, existentes)
    def agregar_clase(self, clase: ClaseAsignada) -> HorarioBuilder:
        error = self.primer_error(clase)
        if error is not None:
            raise ChoqueHorarioError(error)
        self._clases.append(clase)
        return self
    @property
    def clases(self) -> tuple[ClaseAsignada, ...]:
        return tuple(self._clases)
    def horas_de_docente(self, id_docente: int) -> float:
        return sum(c.duracion_horas for c in self._clases if c.docente.id == id_docente)
    def horas_de_paralelo_en(self, codigo_paralelo: str, dia: object) -> float:
        return sum(c.duracion_horas for c in self._clases
                   if c.paralelo.codigo == codigo_paralelo and c.franja.dia == dia)
    def construir(self) -> Horario:
        return Horario.con_clases(self._periodo, self._clases, self._validador)


