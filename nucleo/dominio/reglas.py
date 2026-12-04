"""PATRÓN CHAIN OF RESPONSIBILITY: reglas de validación de choques.

Problema: antes, `Bloque_horario.tiene_conflicto_con` tenía todas las reglas
mezcladas en un solo método con muchos `if`. Agregar una regla obligaba a
modificar ese método (viola OCP) y el mensaje de error no decía qué falló.

Solución: cada regla es un eslabón pequeño (SRP). Si la regla detecta un
problema, devuelve el mensaje; si no, pasa la clase al siguiente eslabón.
Agregar una regla nueva = crear una clase y enlazarla (OCP).

Cadena estándar:
    docente -> espacio (aula/lab) -> paralelo -> tipo de espacio
    -> docente habilitado -> espacio apto -> carga máxima del docente
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.excepciones import ChoqueHorarioError


class ReglaHorario(ABC):
    def __init__(self) -> None:
        self._siguiente: ReglaHorario | None = None

    def enlazar(self, siguiente: ReglaHorario) -> ReglaHorario:
        """Enlaza el siguiente eslabón y lo devuelve para encadenar:
        regla_a.enlazar(regla_b).enlazar(regla_c)"""
        self._siguiente = siguiente
        return siguiente

    def primer_error(self, candidata: ClaseAsignada,
                     existentes: Sequence[ClaseAsignada]) -> str | None:
        """Recorre la cadena y devuelve el primer problema encontrado (o None)."""
        error = self._comprobar(candidata, existentes)
        if error is not None:
            return error
        if self._siguiente is None:
            return None
        return self._siguiente.primer_error(candidata, existentes)

    def validar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> None:
        """Igual que primer_error, pero lanza ChoqueHorarioError."""
        error = self.primer_error(candidata, existentes)
        if error is not None:
            raise ChoqueHorarioError(error)

    @abstractmethod
    def _comprobar(self, candidata: ClaseAsignada,
                   existentes: Sequence[ClaseAsignada]) -> str | None:
        """Cada regla concreta implementa solo SU verificación."""


class ReglaChoqueDocente(ReglaHorario):
    """Un docente no puede estar en dos clases a la misma hora."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        for clase in existentes:
            if clase.docente == candidata.docente and clase.se_cruza_con(candidata):
                return (f"Choque de docente: {candidata.docente.nombre} ya dicta "
                        f"{clase.materia.nombre} ({clase.paralelo}) el {clase.franja}.")
        return None


class ReglaChoqueEspacio(ReglaHorario):
    """Un aula o laboratorio no puede tener dos clases a la misma hora."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        if not candidata.espacio.es_fisico:  # el aula virtual admite clases simultáneas
            return None
        for clase in existentes:
            if clase.espacio == candidata.espacio and clase.se_cruza_con(candidata):
                return (f"Choque de espacio: {candidata.espacio.nombre} está ocupado por "
                        f"{clase.materia.nombre} ({clase.paralelo}) el {clase.franja}.")
        return None


class ReglaChoqueParalelo(ReglaHorario):
    """Un paralelo no puede tener dos materias a la misma hora."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        for clase in existentes:
            if clase.paralelo == candidata.paralelo and clase.se_cruza_con(candidata):
                return (f"Choque de paralelo: {candidata.paralelo} ya tiene "
                        f"{clase.materia.nombre} el {clase.franja}.")
        return None


class ReglaTipoEspacio(ReglaHorario):
    """Las materias de laboratorio solo van en laboratorios (y viceversa)."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        if not candidata.espacio.admite(candidata.materia):  # polimorfismo de Espacio
            return (f"Tipo de espacio incorrecto: {candidata.materia.nombre} necesita "
                    f"{candidata.materia.tipo_espacio.value} y {candidata.espacio.nombre} "
                    f"es {candidata.espacio.tipo.value}.")
        return None


class ReglaDocenteHabilitado(ReglaHorario):
    """El docente debe estar habilitado para dictar la materia."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        if not candidata.docente.puede_dictar(candidata.materia):
            return f"{candidata.docente.nombre} no está habilitado para dictar {candidata.materia.nombre}."
        return None


class ReglaEspacioApto(ReglaHorario):
    """El espacio debe estar disponible y tener capacidad para el paralelo."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        espacio = candidata.espacio
        if not espacio.disponible:
            return f"{espacio.nombre} no está disponible."
        if espacio.capacidad < candidata.paralelo.estudiantes:
            return (f"{espacio.nombre} tiene capacidad {espacio.capacidad} y el paralelo "
                    f"{candidata.paralelo} tiene {candidata.paralelo.estudiantes} estudiantes.")
        return None


class ReglaCargaDocente(ReglaHorario):
    """El docente no puede superar su carga máxima semanal."""

    def _comprobar(self, candidata: ClaseAsignada, existentes: Sequence[ClaseAsignada]) -> str | None:
        horas = sum(c.duracion_horas for c in existentes if c.docente == candidata.docente)
        if horas + candidata.duracion_horas > candidata.docente.max_horas_semana:
            return (f"{candidata.docente.nombre} superaría su carga máxima de "
                    f"{candidata.docente.max_horas_semana} horas semanales.")
        return None


def crear_cadena_reglas() -> ReglaHorario:
    """Arma la cadena estándar y devuelve su primer eslabón."""
    primera = ReglaChoqueDocente()
    (primera
     .enlazar(ReglaChoqueEspacio())
     .enlazar(ReglaChoqueParalelo())
     .enlazar(ReglaTipoEspacio())
     .enlazar(ReglaDocenteHabilitado())
     .enlazar(ReglaEspacioApto())
     .enlazar(ReglaCargaDocente()))
    return primera
