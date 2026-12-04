from __future__ import annotations
from abc import ABC, abstractmethod

from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.excepciones import ChoqueHorarioError
from nucleo.dominio.horario import Horario
from nucleo.dominio.tiempo import FranjaHoraria


class Comando(ABC):
    @abstractmethod
    def ejecutar(self) -> None: ...

    @abstractmethod
    def deshacer(self) -> None: ...

    @property
    @abstractmethod
    def descripcion(self) -> str: ...

class AsignarClase(Comando):
    def __init__(self, horario: Horario, clase: ClaseAsignada) -> None:
        self._horario = horario
        self._clase = clase

    def ejecutar(self) -> None:
        self._horario.agregar(self._clase)  # el horario valida con la cadena de reglas

    def deshacer(self) -> None:
        self._horario.quitar(self._clase)

    @property
    def descripcion(self) -> str:
        return f"Asignar {self._clase}"


class EliminarClase(Comando):
    def __init__(self, horario: Horario, clase: ClaseAsignada) -> None:
        self._horario = horario
        self._clase = clase

    def ejecutar(self) -> None:
        self._horario.quitar(self._clase)

    def deshacer(self) -> None:
        self._horario.agregar(self._clase)

    @property
    def descripcion(self) -> str:
        return f"Eliminar {self._clase}"


class MoverClase(Comando):
    def __init__(self, horario: Horario, clase: ClaseAsignada,
                 nueva_franja: FranjaHoraria, nuevo_espacio: Espacio | None = None) -> None:
        self._horario = horario
        self._original = clase
        self._nueva = clase.mover_a(nueva_franja, nuevo_espacio)

    @property
    def clase_nueva(self) -> ClaseAsignada:
        return self._nueva

    def ejecutar(self) -> None:
        self._horario.quitar(self._original)
        try:
            self._horario.agregar(self._nueva)
        except ChoqueHorarioError:
            self._horario.agregar(self._original)
            raise

    def deshacer(self) -> None:
        self._horario.quitar(self._nueva)
        self._horario.agregar(self._original)

    @property
    def descripcion(self) -> str:
        return f"Mover {self._original.materia.nombre} ({self._original.paralelo}) de {self._original.franja} a {self._nueva.franja}"


class DescartarSemestre(Comando):

    def __init__(self, horario: Horario, semestre: int) -> None:
        self._horario = horario
        self._semestre = semestre
        self._retiradas: tuple[ClaseAsignada, ...] = ()

    @property
    def cantidad(self) -> int:
        return len(self._retiradas)

    def ejecutar(self) -> None:
        self._retiradas = self._horario.retirar_semestre(self._semestre)

    def deshacer(self) -> None:
        self._horario.agregar_varias(self._retiradas)

    @property
    def descripcion(self) -> str:
        return f"Descartar el horario de {self._semestre}° semestre ({len(self._retiradas)} clases)"


class HistorialComandos:
    def __init__(self) -> None:
        self._hechos: list[Comando] = []
        self._deshechos: list[Comando] = []

    def ejecutar(self, comando: Comando) -> None:
        comando.ejecutar()
        self._hechos.append(comando)
        self._deshechos.clear()

    def deshacer(self) -> Comando | None:
        if not self._hechos:
            return None
        comando = self._hechos.pop()
        comando.deshacer()
        self._deshechos.append(comando)
        return comando

    def rehacer(self) -> Comando | None:
        if not self._deshechos:
            return None
        comando = self._deshechos.pop()
        comando.ejecutar()
        self._hechos.append(comando)
        return comando

    @property
    def puede_deshacer(self) -> bool:
        return bool(self._hechos)

    @property
    def puede_rehacer(self) -> bool:
        return bool(self._deshechos)

    def descripciones(self) -> list[str]:
        return [c.descripcion for c in self._hechos]
