"""Horario: agregado principal del dominio.

Contiene TODAS las clases de un período (todos los semestres), porque los
choques de docente y de aula se dan entre semestres distintos.

Encapsulamiento clave: la lista interna `_clases` nunca se entrega; se devuelve
una tupla (inmutable) y la única forma de agregar es `agregar()`, que SIEMPRE
pasa por la cadena de reglas. Por eso un Horario nunca puede tener choques.
"""
from __future__ import annotations

from datetime import time
from typing import Iterable

from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.eventos import EventoHorario, Sujeto, TipoEvento
from nucleo.dominio.excepciones import (ChoqueHorarioError, DatoInvalidoError,
                                        ElementoNoEncontradoError)
from nucleo.dominio.reglas import ReglaHorario, crear_cadena_reglas
from nucleo.dominio.tiempo import Dia, FranjaHoraria


class Horario(Sujeto):
    def __init__(self, periodo: str, validador: ReglaHorario | None = None) -> None:
        if not periodo.strip():
            raise DatoInvalidoError("El horario necesita un período académico.")
        super().__init__()
        self._periodo = periodo.strip()
        # DIP: depende de la abstracción ReglaHorario, no de reglas concretas.
        self._validador = validador or crear_cadena_reglas()
        self._clases: list[ClaseAsignada] = []

    @property
    def periodo(self) -> str:
        return self._periodo

    @property
    def validador(self) -> ReglaHorario:
        return self._validador

    @property
    def clases(self) -> tuple[ClaseAsignada, ...]:
        return tuple(sorted(self._clases, key=lambda c: c.clave_orden))

    # ------------------------------------------------------------ cambios
    def agregar(self, clase: ClaseAsignada) -> None:
        """Agrega la clase si cumple todas las reglas; si no, ChoqueHorarioError."""
        self._validador.validar(clase, self._clases)
        self._clases.append(clase)
        self._notificar(EventoHorario(TipoEvento.CLASE_ASIGNADA, self._periodo, (clase,)))

    def quitar(self, clase: ClaseAsignada) -> None:
        if clase not in self._clases:
            raise ElementoNoEncontradoError(f"La clase no está en el horario: {clase}")
        self._clases.remove(clase)
        self._notificar(EventoHorario(TipoEvento.CLASE_ELIMINADA, self._periodo, (clase,)))

    def agregar_varias(self, clases: Iterable[ClaseAsignada]) -> None:
        """Agrega varias clases como una sola operación: todas o ninguna, y un solo aviso."""
        nuevas = list(clases)
        agregadas: list[ClaseAsignada] = []
        try:
            for clase in nuevas:
                self._validador.validar(clase, self._clases)
                self._clases.append(clase)
                agregadas.append(clase)
        except ChoqueHorarioError:
            for clase in agregadas:  # se deshace lo parcial: el horario nunca queda a medias
                self._clases.remove(clase)
            raise
        if nuevas:
            self._notificar(EventoHorario(TipoEvento.CLASE_ASIGNADA, self._periodo, tuple(nuevas)))

    def retirar_semestre(self, semestre: int) -> tuple[ClaseAsignada, ...]:
        """Quita todas las clases de un semestre y avisa una sola vez."""
        retiradas = self.clases_de_semestre(semestre)
        for clase in retiradas:
            self._clases.remove(clase)
        if retiradas:
            self._notificar(EventoHorario(TipoEvento.CLASE_ELIMINADA, self._periodo, retiradas))
        return retiradas

    def publicar(self, semestre: int | None = None) -> None:
        """Avisa a los observadores que el horario (o un semestre) quedó listo."""
        afectadas = self.clases if semestre is None else self.clases_de_semestre(semestre)
        self._notificar(EventoHorario(TipoEvento.HORARIO_PUBLICADO, self._periodo, afectadas))

    # ------------------------------------------------------------ consultas
    def contiene(self, clase: ClaseAsignada) -> bool:
        return clase in self._clases

    def _filtrar(self, condicion) -> tuple[ClaseAsignada, ...]:
        return tuple(c for c in self.clases if condicion(c))

    def clases_de_paralelo(self, codigo: str) -> tuple[ClaseAsignada, ...]:
        codigo = codigo.strip().upper()
        return self._filtrar(lambda c: c.paralelo.codigo == codigo)

    def clases_de_semestre(self, semestre: int) -> tuple[ClaseAsignada, ...]:
        return self._filtrar(lambda c: c.paralelo.semestre == semestre)

    def clases_de_docente(self, id_docente: int) -> tuple[ClaseAsignada, ...]:
        return self._filtrar(lambda c: c.docente.id == id_docente)

    def clases_de_espacio(self, id_espacio: int) -> tuple[ClaseAsignada, ...]:
        return self._filtrar(lambda c: c.espacio.id == id_espacio)

    def espacio_libre(self, id_espacio: int, franja: FranjaHoraria) -> bool:
        """¿El espacio no tiene ninguna clase que se cruce con la franja?"""
        return not any(c.franja.se_cruza_con(franja) for c in self.clases_de_espacio(id_espacio))

    def clases_en(self, dia: Dia, hora: time) -> tuple[ClaseAsignada, ...]:
        """Clases que se están dictando en ese momento (p. ej. 'ahora')."""
        return self._filtrar(lambda c: c.franja.dia == dia and c.franja.inicio <= hora < c.franja.fin)

    def horas_de_docente(self, id_docente: int) -> float:
        return sum(c.duracion_horas for c in self.clases_de_docente(id_docente))

    @classmethod
    def con_clases(cls, periodo: str, clases: Iterable[ClaseAsignada],
                   validador: ReglaHorario | None = None) -> Horario:
        """Reconstruye un horario (por ejemplo, desde la BD) validando cada clase."""
        horario = cls(periodo, validador)
        for clase in clases:
            horario.agregar(clase)
        return horario

    def __len__(self) -> int:
        return len(self._clases)
