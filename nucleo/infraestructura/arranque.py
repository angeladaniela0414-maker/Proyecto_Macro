from __future__ import annotations

from nucleo.aplicacion.fachada import GeneradorHorariosFacade
from nucleo.dominio.repositorios import FabricaRepositorios
from nucleo.infraestructura.configuracion import Configuracion
from nucleo.infraestructura.json_legado import FabricaRepositoriosJson
from nucleo.infraestructura.memoria import FabricaRepositoriosMemoria


def crear_fabrica_repositorios(config: Configuracion | None = None) -> FabricaRepositorios:
    config = config or Configuracion()
    if config.origen_datos == "json":
        return FabricaRepositoriosJson(config.ruta_json)
    return FabricaRepositoriosMemoria()


def crear_fachada(config: Configuracion | None = None) -> GeneradorHorariosFacade:
    return GeneradorHorariosFacade(crear_fabrica_repositorios(config))
