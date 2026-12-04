"""Objetos de valor relacionados con el tiempo: Dia y FranjaHoraria.

Son inmutables (Enum y dataclass frozen): una franja "Lunes 07:00-09:00" nunca
cambia; si se necesita otra franja se crea un objeto nuevo.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from enum import Enum

from nucleo.dominio.excepciones import DatoInvalidoError


def _normalizar(texto: str) -> str:
    """Quita tildes y pasa a minúsculas: 'Miércoles' -> 'miercoles'."""
    sin_tildes = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in sin_tildes if not unicodedata.combining(c)).strip().lower()


class Dia(Enum):
    LUNES = "Lunes"
    MARTES = "Martes"
    MIERCOLES = "Miércoles"
    JUEVES = "Jueves"
    VIERNES = "Viernes"
    SABADO = "Sábado"

    @property
    def orden(self) -> int:
        """Posición del día en la semana (sirve para ordenar)."""
        return list(Dia).index(self)

    @classmethod
    def desde_texto(cls, texto: str) -> Dia:
        """Acepta 'Miércoles', 'miercoles', 'MIERCOLES'..."""
        buscado = _normalizar(texto)
        for dia in cls:
            if _normalizar(dia.value) == buscado:
                return dia
        raise DatoInvalidoError(f"Día no válido: {texto!r}")

    def __str__(self) -> str:
        return self.value


def _leer_hora(valor: str | time) -> time:
    if isinstance(valor, time):
        return valor
    try:
        return time.fromisoformat(valor.strip())  # acepta '07:00' y '07:00:00'
    except (ValueError, AttributeError) as error:
        raise DatoInvalidoError(f"Hora no válida: {valor!r}") from error


@dataclass(frozen=True)
class FranjaHoraria:
    """Un intervalo de tiempo de un día. Objeto de valor inmutable."""

    dia: Dia
    inicio: time
    fin: time

    def __post_init__(self) -> None:
        # Validación en el constructor: no puede existir una franja inválida.
        if not isinstance(self.dia, Dia):
            raise DatoInvalidoError("El día debe ser un valor de Dia.")
        if self.inicio >= self.fin:
            raise DatoInvalidoError(
                f"La hora de inicio ({self.inicio:%H:%M}) debe ser menor que la de fin ({self.fin:%H:%M})."
            )

    @classmethod
    def desde_texto(cls, dia: str | Dia, inicio: str | time, fin: str | time) -> FranjaHoraria:
        dia_valido = dia if isinstance(dia, Dia) else Dia.desde_texto(dia)
        return cls(dia_valido, _leer_hora(inicio), _leer_hora(fin))

    @property
    def duracion_horas(self) -> float:
        minutos = (self.fin.hour * 60 + self.fin.minute) - (self.inicio.hour * 60 + self.inicio.minute)
        return minutos / 60

    @property
    def clave_orden(self) -> tuple[int, time]:
        return (self.dia.orden, self.inicio)

    def se_cruza_con(self, otra: FranjaHoraria) -> bool:
        """Dos franjas chocan si son el mismo día y sus intervalos se solapan.

        07:00-09:00 y 09:00-11:00 NO chocan (una termina cuando empieza la otra).
        """
        return self.dia == otra.dia and self.inicio < otra.fin and otra.inicio < self.fin

    def es_contigua_a(self, otra: FranjaHoraria) -> bool:
        """True si `otra` empieza justo cuando termina esta (mismo día)."""
        return self.dia == otra.dia and self.fin == otra.inicio

    def unir(self, otra: FranjaHoraria) -> FranjaHoraria:
        """Une dos franjas contiguas en una sola (07-08 + 08-09 = 07-09)."""
        if not self.es_contigua_a(otra):
            raise DatoInvalidoError(f"Las franjas {self} y {otra} no son contiguas.")
        return FranjaHoraria(self.dia, self.inicio, otra.fin)

    def trasladar(self, dia: Dia, inicio: str | time) -> FranjaHoraria:
        """Misma duración, otro día/hora (se usa para 'mover' una clase)."""
        nuevo_inicio = _leer_hora(inicio)
        duracion = timedelta(hours=self.duracion_horas)
        nuevo_fin = (datetime.combine(datetime.min, nuevo_inicio) + duracion).time()
        return FranjaHoraria(dia, nuevo_inicio, nuevo_fin)

    def __str__(self) -> str:
        return f"{self.dia} {self.inicio:%H:%M}-{self.fin:%H:%M}"
