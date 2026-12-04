"""Interfaces (puertos) de persistencia.

DIP: el núcleo depende de ESTAS abstracciones; JSON o memoria son
detalles que se enchufan desde afuera (capa de infraestructura).

ISP: en lugar de un "RepositorioGigante" con 40 métodos, hay una interfaz
pequeña por cada tipo de dato. Quien solo consulta horarios depende solo de
RepositorioHorarios.

ABSTRACT FACTORY (interfaz): `FabricaRepositorios` crea la *familia completa*
de repositorios. Las familias concretas (memoria, JSON) garantizan
que no se mezclen repositorios de orígenes distintos por error.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

from nucleo.dominio.academico import Materia, Paralelo
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.horario import Horario
from nucleo.dominio.tiempo import FranjaHoraria
from nucleo.dominio.usuarios import Docente, Estudiante


class RepositorioMaterias(ABC):
    @abstractmethod
    def guardar(self, materia: Materia) -> None: ...

    @abstractmethod
    def obtener(self, codigo: str) -> Materia:
        """Lanza ElementoNoEncontradoError si no existe."""

    @abstractmethod
    def listar(self) -> list[Materia]: ...

    def listar_por_semestre(self, semestre: int) -> list[Materia]:
        return [m for m in self.listar() if m.semestre == semestre]


class RepositorioParalelos(ABC):
    @abstractmethod
    def guardar(self, paralelo: Paralelo) -> None: ...

    @abstractmethod
    def obtener(self, codigo: str) -> Paralelo: ...

    @abstractmethod
    def listar(self) -> list[Paralelo]: ...

    def listar_por_semestre(self, semestre: int) -> list[Paralelo]:
        return [p for p in self.listar() if p.semestre == semestre]

    def semestres(self) -> list[int]:
        return sorted({p.semestre for p in self.listar()})


class RepositorioEstudiantes(ABC):
    @abstractmethod
    def guardar(self, estudiante: Estudiante) -> None: ...

    @abstractmethod
    def obtener(self, id_estudiante: int) -> Estudiante: ...

    @abstractmethod
    def listar(self) -> list[Estudiante]: ...

    def listar_por_paralelo(self, codigo: str) -> list[Estudiante]:
        return [e for e in self.listar() if e.paralelo == codigo.strip().upper()]


class RepositorioDocentes(ABC):
    @abstractmethod
    def guardar(self, docente: Docente) -> None: ...

    @abstractmethod
    def obtener(self, id_docente: int) -> Docente: ...

    @abstractmethod
    def listar(self) -> list[Docente]: ...


class RepositorioEspacios(ABC):
    @abstractmethod
    def guardar(self, espacio: Espacio) -> None: ...

    @abstractmethod
    def obtener(self, id_espacio: int) -> Espacio: ...

    @abstractmethod
    def listar(self) -> list[Espacio]: ...


class RepositorioFranjas(ABC):
    """Franjas base (normalmente de 1 hora) en las que se puede dictar clase."""

    @abstractmethod
    def guardar(self, franja: FranjaHoraria) -> None: ...

    @abstractmethod
    def listar(self) -> list[FranjaHoraria]: ...


class RepositorioHorarios(ABC):
    @abstractmethod
    def guardar(self, horario: Horario) -> None: ...

    @abstractmethod
    def obtener(self, periodo: str) -> Horario | None:
        """Devuelve None si todavía no se generó el horario del período."""


class FabricaRepositorios(ABC):
    """ABSTRACT FACTORY: crea una familia coherente de repositorios.

    Cada método debe devolver SIEMPRE la misma instancia (para que todos
    compartan los mismos datos).
    """

    @abstractmethod
    def materias(self) -> RepositorioMaterias: ...

    @abstractmethod
    def paralelos(self) -> RepositorioParalelos: ...

    @abstractmethod
    def estudiantes(self) -> RepositorioEstudiantes: ...

    @abstractmethod
    def docentes(self) -> RepositorioDocentes: ...

    @abstractmethod
    def espacios(self) -> RepositorioEspacios: ...

    @abstractmethod
    def franjas(self) -> RepositorioFranjas: ...

    @abstractmethod
    def horarios(self) -> RepositorioHorarios: ...
