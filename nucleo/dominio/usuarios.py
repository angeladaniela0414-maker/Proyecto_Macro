"""Jerarquía de usuarios del sistema (abstracción, herencia y polimorfismo).

- `Usuario` es abstracta: define lo común (id, nombre, correo) y obliga a
  cada rol a declarar sus permisos y qué parte del horario puede ver.
- La contraseña NO está aquí: autenticar es responsabilidad de la API /
  el login web con SQL Server (SRP). El dominio solo necesita saber quién es y qué puede hacer.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum
from typing import TYPE_CHECKING, Iterable

from nucleo.dominio.excepciones import DatoInvalidoError, PermisoDenegadoError

if TYPE_CHECKING:  # solo para type hints; evita importaciones circulares
    from nucleo.dominio.academico import Materia
    from nucleo.dominio.clase import ClaseAsignada
    from nucleo.dominio.horario import Horario


class Rol(Enum):
    ADMINISTRADOR = "Administrador"
    GESTION_ACADEMICA = "Gestion Academica"
    DOCENTE = "Docente"
    ESTUDIANTE = "Estudiante"


class Permiso(Enum):
    CARGAR_DATOS_BASE = "cargar paralelos, semestres y estudiantes"
    REGISTRAR_DATOS_ACADEMICOS = "registrar materias, docentes, aulas y franjas"
    GENERAR_HORARIOS = "generar y modificar horarios"
    CONSULTAR_TODOS_LOS_HORARIOS = "consultar cualquier horario"
    CONSULTAR_PERSONAS = "consultar la lista de docentes y estudiantes"
    CONSULTAR_HORARIO_PROPIO = "consultar su propio horario"


class Usuario(ABC):
    def __init__(self, id_usuario: int, nombre: str, correo: str = "") -> None:
        if not nombre.strip():
            raise DatoInvalidoError("El usuario necesita un nombre.")
        if correo and "@" not in correo:
            raise DatoInvalidoError(f"Correo no válido: {correo!r}")
        self._id = id_usuario
        self._nombre = nombre.strip()
        self._correo = correo.strip()

    @property
    def id(self) -> int:
        return self._id

    @property
    def nombre(self) -> str:
        return self._nombre

    @property
    def correo(self) -> str:
        return self._correo

    @property
    @abstractmethod
    def rol(self) -> Rol: ...

    @abstractmethod
    def permisos(self) -> frozenset[Permiso]:
        """Cada rol declara lo que puede hacer."""

    @abstractmethod
    def clases_visibles(self, horario: Horario) -> tuple[ClaseAsignada, ...]:
        """Polimorfismo: cada rol 've' una parte distinta del horario."""

    def puede(self, permiso: Permiso) -> bool:
        return permiso in self.permisos()

    def __eq__(self, otro: object) -> bool:
        return isinstance(otro, Usuario) and otro.rol == self.rol and otro._id == self._id

    def __hash__(self) -> int:
        return hash((self.rol, self._id))

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self._id}, nombre={self._nombre!r})"

    def __str__(self) -> str:
        return self._nombre


class Administrador(Usuario):
    """Carga la información base: paralelos, semestres y estudiantes."""

    @property
    def rol(self) -> Rol:
        return Rol.ADMINISTRADOR

    def permisos(self) -> frozenset[Permiso]:
        return frozenset({Permiso.CARGAR_DATOS_BASE, Permiso.CONSULTAR_TODOS_LOS_HORARIOS,
                          Permiso.CONSULTAR_PERSONAS})

    def clases_visibles(self, horario: Horario) -> tuple[ClaseAsignada, ...]:
        return horario.clases


class GestorAcademico(Usuario):
    """Registra materias, docentes, aulas, franjas y genera los horarios."""

    @property
    def rol(self) -> Rol:
        return Rol.GESTION_ACADEMICA

    def permisos(self) -> frozenset[Permiso]:
        return frozenset({
            Permiso.REGISTRAR_DATOS_ACADEMICOS,
            Permiso.GENERAR_HORARIOS,
            Permiso.CONSULTAR_TODOS_LOS_HORARIOS,
            Permiso.CONSULTAR_PERSONAS,
        })

    def clases_visibles(self, horario: Horario) -> tuple[ClaseAsignada, ...]:
        return horario.clases


class Docente(Usuario):
    """Usuario que además es un recurso del horario (dicta materias)."""

    def __init__(self, id_usuario: int, nombre: str, correo: str = "",
                 materias_habilitadas: Iterable[str] = (), max_horas_semana: int = 40) -> None:
        super().__init__(id_usuario, nombre, correo)
        if not 1 <= max_horas_semana <= 60:
            raise DatoInvalidoError("La carga máxima debe estar entre 1 y 60 horas.")
        self._materias = {codigo.strip() for codigo in materias_habilitadas if codigo.strip()}
        self._max_horas = max_horas_semana

    @property
    def rol(self) -> Rol:
        return Rol.DOCENTE

    @property
    def materias_habilitadas(self) -> frozenset[str]:
        # Devolvemos una copia inmutable: desde fuera no se puede modificar el set interno.
        return frozenset(self._materias)

    @property
    def max_horas_semana(self) -> int:
        return self._max_horas

    def habilitar_materia(self, codigo: str) -> None:
        if not codigo.strip():
            raise DatoInvalidoError("Código de materia vacío.")
        self._materias.add(codigo.strip())

    def puede_dictar(self, materia: Materia) -> bool:
        return materia.codigo in self._materias

    def permisos(self) -> frozenset[Permiso]:
        return frozenset({Permiso.CONSULTAR_HORARIO_PROPIO})

    def clases_visibles(self, horario: Horario) -> tuple[ClaseAsignada, ...]:
        return horario.clases_de_docente(self.id)


class Estudiante(Usuario):
    def __init__(self, id_usuario: int, nombre: str, correo: str = "", paralelo: str = "") -> None:
        super().__init__(id_usuario, nombre, correo)
        if not paralelo.strip():
            raise DatoInvalidoError("El estudiante debe pertenecer a un paralelo.")
        self._paralelo = paralelo.strip().upper()

    @property
    def rol(self) -> Rol:
        return Rol.ESTUDIANTE

    @property
    def paralelo(self) -> str:
        return self._paralelo

    def permisos(self) -> frozenset[Permiso]:
        return frozenset({Permiso.CONSULTAR_HORARIO_PROPIO})

    def clases_visibles(self, horario: Horario) -> tuple[ClaseAsignada, ...]:
        return horario.clases_de_paralelo(self._paralelo)


def exigir_permiso(usuario: Usuario, permiso: Permiso) -> None:
    """Lanza PermisoDenegadoError si el usuario no tiene el permiso."""
    if not usuario.puede(permiso):
        raise PermisoDenegadoError(f"{usuario.rol.value} no puede {permiso.value}.")
