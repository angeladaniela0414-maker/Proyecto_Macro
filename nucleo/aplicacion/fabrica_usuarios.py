from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Mapping

from nucleo.dominio.excepciones import DatoInvalidoError
from nucleo.dominio.usuarios import (Administrador, Docente, Estudiante, GestorAcademico,
                                     Rol, Usuario)

DatosUsuario = Mapping[str, Any]


class CreadorUsuario(ABC):
    def crear(self, datos: DatosUsuario) -> Usuario:
        """Pasos comunes a todos los roles + llamada al método fábrica."""
        try:
            id_usuario = int(datos["id"])
        except (KeyError, TypeError, ValueError) as error:
            raise DatoInvalidoError("El usuario necesita un 'id' numérico.") from error
        nombre = str(datos.get("nombre", "")).strip()
        correo = str(datos.get("correo", "") or "").strip()
        return self._crear_usuario(id_usuario, nombre, correo, datos)

    @abstractmethod
    def _crear_usuario(self, id_usuario: int, nombre: str, correo: str, datos: DatosUsuario) -> Usuario:



class CreadorAdministrador(CreadorUsuario):
    def _crear_usuario(self, id_usuario: int, nombre: str, correo: str, datos: DatosUsuario) -> Usuario:
        return Administrador(id_usuario, nombre, correo)


class CreadorGestorAcademico(CreadorUsuario):
    def _crear_usuario(self, id_usuario: int, nombre: str, correo: str, datos: DatosUsuario) -> Usuario:
        return GestorAcademico(id_usuario, nombre, correo)

class CreadorDocente(CreadorUsuario):
    def _crear_usuario(self, id_usuario: int, nombre: str, correo: str, datos: DatosUsuario) -> Usuario:
        return Docente(id_usuario, nombre, correo, materias_habilitadas=datos.get("materias") or [], max_horas_semana=int(datos.get("max_horas_semana", 40)))


class CreadorEstudiante(CreadorUsuario):
    def _crear_usuario(self, id_usuario: int, nombre: str, correo: str, datos: DatosUsuario) -> Usuario:
        return Estudiante(id_usuario, nombre, correo, paralelo=str(datos.get("paralelo", "")))

_CREADORES: dict[Rol, CreadorUsuario] = {
    Rol.ADMINISTRADOR: CreadorAdministrador(),
    Rol.GESTION_ACADEMICA: CreadorGestorAcademico(),
    Rol.DOCENTE: CreadorDocente(),
    Rol.ESTUDIANTE: CreadorEstudiante(),
}


def rol_desde_texto(texto: str | Rol) -> Rol:
    if isinstance(texto, Rol):
        return texto
    buscado = texto.strip().lower().replace("_", " ").replace("ó", "o")
    for rol in Rol:
        if rol.value.lower() == buscado or rol.name.lower().replace("_", " ") == buscado:
            return rol
    raise DatoInvalidoError(f"Rol desconocido: {texto!r}")


def creador_para(rol: str | Rol) -> CreadorUsuario:
    return _CREADORES[rol_desde_texto(rol)]


def crear_usuario(rol: str | Rol, datos: DatosUsuario) -> Usuario:
    return creador_para(rol).crear(datos)
