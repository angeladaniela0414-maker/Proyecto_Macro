from __future__ import annotations
from collections import defaultdict
from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.eventos import EventoHorario, Observador, TipoEvento


class BandejaNotificaciones:
    def __init__(self) -> None:
        self._mensajes: dict[str, list[str]] = defaultdict(list)

    @staticmethod
    def clave_docente(id_docente: int) -> str:
        return f"docente:{id_docente}"
    @staticmethod
    def clave_paralelo(codigo: str) -> str:
        return f"paralelo:{codigo.strip().upper()}"

    def agregar(self, destinatario: str, mensaje: str) -> None:
        self._mensajes[destinatario].append(mensaje)
    def de(self, destinatario: str) -> tuple[str, ...]:
        return tuple(self._mensajes.get(destinatario, ()))


def _mensaje(evento: EventoHorario, clases: list[ClaseAsignada]) -> str:
    if evento.tipo is TipoEvento.HORARIO_PUBLICADO:
        return f"Se publicó tu horario del período {evento.periodo} ({len(clases)} clases)."
    if len(clases) > 1:
        verbo = "Se agregaron" if evento.tipo is TipoEvento.CLASE_ASIGNADA else "Se retiraron"
        return f"{verbo} {len(clases)} clases de tu horario del período {evento.periodo}."
    clase = clases[0]
    if evento.tipo is TipoEvento.CLASE_ASIGNADA:
        return (f"Nueva clase: {clase.materia.nombre} ({clase.paralelo}) el {clase.franja} "
                f"en {clase.espacio.nombre}.")
    return f"Se retiró la clase {clase.materia.nombre} ({clase.paralelo}) del {clase.franja}."


class NotificadorDocentes(Observador):
    def __init__(self, bandeja: BandejaNotificaciones) -> None:
        self._bandeja = bandeja
    def actualizar(self, evento: EventoHorario) -> None:
        por_docente: dict[int, list[ClaseAsignada]] = defaultdict(list)
        for clase in evento.clases:
            por_docente[clase.docente.id].append(clase)
        for id_docente, clases in por_docente.items():
            self._bandeja.agregar(BandejaNotificaciones.clave_docente(id_docente), _mensaje(evento, clases))


class NotificadorEstudiantes(Observador):
    def __init__(self, bandeja: BandejaNotificaciones) -> None:
        self._bandeja = bandeja
    def actualizar(self, evento: EventoHorario) -> None:
        por_paralelo: dict[str, list[ClaseAsignada]] = defaultdict(list)
        for clase in evento.clases:
            por_paralelo[clase.paralelo.codigo].append(clase)
        for codigo, clases in por_paralelo.items():
            self._bandeja.agregar(BandejaNotificaciones.clave_paralelo(codigo), _mensaje(evento, clases))



