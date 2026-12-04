from __future__ import annotations

from nucleo.dominio.academico import Materia, Paralelo
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.excepciones import ElementoNoEncontradoError
from nucleo.dominio.horario import Horario
from nucleo.dominio.repositorios import (FabricaRepositorios, RepositorioDocentes,
                                         RepositorioEspacios, RepositorioEstudiantes,
                                         RepositorioFranjas, RepositorioHorarios,
                                         RepositorioMaterias, RepositorioParalelos)
from nucleo.dominio.tiempo import FranjaHoraria
from nucleo.dominio.usuarios import Docente, Estudiante


def _obtener(datos: dict, clave: object, que: str):
    try:
        return datos[clave]
    except KeyError as error:
        raise ElementoNoEncontradoError(f"No existe {que} {clave!r}.") from error


class RepositorioMateriasMemoria(RepositorioMaterias):
    def __init__(self) -> None:
        self._datos: dict[str, Materia] = {}

    def guardar(self, materia: Materia) -> None:
        self._datos[materia.codigo] = materia

    def obtener(self, codigo: str) -> Materia:
        return _obtener(self._datos, codigo.strip(), "la materia")

    def listar(self) -> list[Materia]:
        return sorted(self._datos.values(), key=lambda m: (m.semestre, m.codigo))


class RepositorioParalelosMemoria(RepositorioParalelos):
    def __init__(self) -> None:
        self._datos: dict[str, Paralelo] = {}

    def guardar(self, paralelo: Paralelo) -> None:
        self._datos[paralelo.codigo] = paralelo

    def obtener(self, codigo: str) -> Paralelo:
        return _obtener(self._datos, codigo.strip().upper(), "el paralelo")

    def listar(self) -> list[Paralelo]:
        return sorted(self._datos.values(), key=lambda p: (p.semestre, p.letra))


class RepositorioEstudiantesMemoria(RepositorioEstudiantes):
    def __init__(self) -> None:
        self._datos: dict[int, Estudiante] = {}

    def guardar(self, estudiante: Estudiante) -> None:
        self._datos[estudiante.id] = estudiante

    def obtener(self, id_estudiante: int) -> Estudiante:
        return _obtener(self._datos, id_estudiante, "el estudiante")

    def listar(self) -> list[Estudiante]:
        return sorted(self._datos.values(), key=lambda e: e.nombre)


class RepositorioDocentesMemoria(RepositorioDocentes):
    def __init__(self) -> None:
        self._datos: dict[int, Docente] = {}

    def guardar(self, docente: Docente) -> None:
        self._datos[docente.id] = docente

    def obtener(self, id_docente: int) -> Docente:
        return _obtener(self._datos, id_docente, "el docente")

    def listar(self) -> list[Docente]:
        return sorted(self._datos.values(), key=lambda d: d.id)


class RepositorioEspaciosMemoria(RepositorioEspacios):
    def __init__(self) -> None:
        self._datos: dict[int, Espacio] = {}

    def guardar(self, espacio: Espacio) -> None:
        self._datos[espacio.id] = espacio

    def obtener(self, id_espacio: int) -> Espacio:
        return _obtener(self._datos, id_espacio, "el espacio")

    def listar(self) -> list[Espacio]:
        return sorted(self._datos.values(), key=lambda e: e.id)


class RepositorioFranjasMemoria(RepositorioFranjas):
    def __init__(self) -> None:
        self._datos: set[FranjaHoraria] = set()  # frozen -> se puede guardar en un set

    def guardar(self, franja: FranjaHoraria) -> None:
        self._datos.add(franja)

    def listar(self) -> list[FranjaHoraria]:
        return sorted(self._datos, key=lambda f: f.clave_orden)


class RepositorioHorariosMemoria(RepositorioHorarios):
    def __init__(self) -> None:
        self._datos: dict[str, Horario] = {}

    def guardar(self, horario: Horario) -> None:
        self._datos[horario.periodo] = horario

    def obtener(self, periodo: str) -> Horario | None:
        return self._datos.get(periodo)


class FabricaRepositoriosMemoria(FabricaRepositorios):
    """Familia concreta "en memoria" (Abstract Factory)."""

    def __init__(self) -> None:
        self._materias = RepositorioMateriasMemoria()
        self._paralelos = RepositorioParalelosMemoria()
        self._estudiantes = RepositorioEstudiantesMemoria()
        self._docentes = RepositorioDocentesMemoria()
        self._espacios = RepositorioEspaciosMemoria()
        self._franjas = RepositorioFranjasMemoria()
        self._horarios: RepositorioHorarios = RepositorioHorariosMemoria()

    def materias(self) -> RepositorioMaterias:
        return self._materias

    def paralelos(self) -> RepositorioParalelos:
        return self._paralelos

    def estudiantes(self) -> RepositorioEstudiantes:
        return self._estudiantes

    def docentes(self) -> RepositorioDocentes:
        return self._docentes

    def espacios(self) -> RepositorioEspacios:
        return self._espacios

    def franjas(self) -> RepositorioFranjas:
        return self._franjas

    def horarios(self) -> RepositorioHorarios:
        return self._horarios
