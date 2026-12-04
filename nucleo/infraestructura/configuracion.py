from __future__ import annotations

import os
from pathlib import Path
from typing import ClassVar

RAIZ_PROYECTO = Path(__file__).resolve().parents[2]


class Configuracion:
    _instancia: ClassVar[Configuracion | None] = None

    def __new__(cls) -> Configuracion:
        if cls._instancia is None:
            instancia = super().__new__(cls)
            instancia._cargar()
            cls._instancia = instancia
        return cls._instancia

    def _cargar(self) -> None:
        self._origen = os.getenv("ORIGEN_DATOS", "json").strip().lower()
        self._ruta_json = Path(os.getenv("RUTA_JSON", str(RAIZ_PROYECTO / "datos_horario.json")))
        self._periodo = os.getenv("PERIODO_ACADEMICO", "2026-2027")

    @classmethod
    def reiniciar(cls) -> None:
        """Olvida la instancia (solo para pruebas o tras cambiar variables)."""
        cls._instancia = None

    @property
    def origen_datos(self) -> str:
        return self._origen

    @property
    def ruta_json(self) -> Path:
        return self._ruta_json

    @property
    def periodo(self) -> str:
        return self._periodo
