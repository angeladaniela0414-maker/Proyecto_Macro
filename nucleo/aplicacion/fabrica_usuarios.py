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

