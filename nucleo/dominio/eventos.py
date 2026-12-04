"""PATRÓN OBSERVER (parte del dominio): Sujeto, Observador y EventoHorario.

Problema: cuando el horario cambia (se genera, se mueve o elimina una clase),
docentes y estudiantes deben enterarse. Si el Horario llamara directamente a
"enviar correo" o "guardar notificación", quedaría acoplado a esos detalles.

Solución: el Horario es un *Sujeto* que solo avisa "algo cambió". Los
*Observadores* (notificador de docentes, de estudiantes, un futuro envío de
correos...) se suscriben y deciden qué hacer. Agregar un observador nuevo no
modifica el Horario (OCP + DIP).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from nucleo.dominio.clase import ClaseAsignada


class TipoEvento(Enum):
    CLASE_ASIGNADA = "asignada"
    CLASE_ELIMINADA = "eliminada"
    HORARIO_PUBLICADO = "publicado"


@dataclass(frozen=True)
class EventoHorario:
    tipo: TipoEvento
    periodo: str
    clases: tuple[ClaseAsignada, ...]  # clases afectadas por el cambio


class Observador(ABC):
    @abstractmethod
    def actualizar(self, evento: EventoHorario) -> None: ...


class Sujeto:
    """Clase base reutilizable para cualquier objeto observable."""

    def __init__(self) -> None:
        self._observadores: list[Observador] = []

    def suscribir(self, observador: Observador) -> None:
        if observador not in self._observadores:
            self._observadores.append(observador)

    def desuscribir(self, observador: Observador) -> None:
        if observador in self._observadores:
            self._observadores.remove(observador)

    def _notificar(self, evento: EventoHorario) -> None:
        for observador in list(self._observadores):
            observador.actualizar(evento)
