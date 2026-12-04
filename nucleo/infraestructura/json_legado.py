from __future__ import annotations

import json
import warnings
from pathlib import Path
from typing import Any

from nucleo.aplicacion.fabrica_usuarios import crear_usuario
from nucleo.dominio.academico import Materia, Paralelo, TipoEspacio
from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.espacios import AulaVirtual, crear_espacio
from nucleo.dominio.excepciones import ErrorDominio
from nucleo.dominio.horario import Horario
from nucleo.dominio.repositorios import (RepositorioDocentes, RepositorioEspacios,
                                         RepositorioHorarios, RepositorioMaterias,
                                         RepositorioParalelos)
from nucleo.dominio.tiempo import FranjaHoraria
from nucleo.dominio.usuarios import Docente, Estudiante, Rol
from nucleo.infraestructura.memoria import FabricaRepositoriosMemoria

ID_AULA_VIRTUAL = 0


class RepositorioHorariosJson(RepositorioHorarios):
    """Lee/escribe la clave 'sesiones' del JSON antiguo."""

    def __init__(self, ruta: Path, datos: dict[str, Any], materias: RepositorioMaterias,
                 paralelos: RepositorioParalelos, docentes: RepositorioDocentes,
                 espacios: RepositorioEspacios) -> None:
        self._ruta = ruta
        self._datos = datos
        self._materias, self._paralelos = materias, paralelos
        self._docentes, self._espacios = docentes, espacios

    def obtener(self, periodo: str) -> Horario | None:
        sesiones = self._datos.get("sesiones") or []
        if not sesiones:
            return None
        horario = Horario(periodo)
        for s in sesiones:
            try:
                id_salon = s.get("id_salon")
                clase = ClaseAsignada(
                    self._materias.obtener(s["codigo_asignatura"]),
                    self._paralelos.obtener(s["paralelo"]),
                    self._docentes.obtener(int(s["id_profesor"])),
                    self._espacios.obtener(ID_AULA_VIRTUAL if id_salon is None else int(id_salon)),
                    FranjaHoraria.desde_texto(s["dia"], s["hora_inicio"], s["hora_fin"]),
                )
                horario.agregar(clase)
            except (ErrorDominio, KeyError) as error:
                # Datos antiguos inconsistentes: se omiten, pero se avisa.
                warnings.warn(f"Sesión omitida del JSON: {s} ({error})", stacklevel=2)
        return horario

    def guardar(self, horario: Horario) -> None:
        sesiones, por_paralelo, por_semestre = [], {}, {}
        for c in horario.clases:
            inicio, fin = f"{c.franja.inicio:%H:%M}", f"{c.franja.fin:%H:%M}"
            sesiones.append({
                "dia": c.franja.dia.value, "hora_inicio": inicio, "hora_fin": fin,
                "codigo_asignatura": c.materia.codigo, "id_profesor": c.docente.id,
                "id_salon": c.espacio.id if c.espacio.es_fisico else None,
                "paralelo": c.paralelo.codigo,
            })
            resumen = f"{c.franja.dia.value} {inicio}-{fin} | {c.materia.codigo}"
            por_paralelo.setdefault(c.paralelo.codigo, []).append(resumen)
            por_semestre.setdefault(str(c.paralelo.semestre), []).append(f"{c.paralelo.codigo} | {resumen}")
        self._datos["sesiones"] = sesiones
        self._datos["horarios"] = {"por_paralelo": por_paralelo, "por_semestre": por_semestre}
        self._ruta.write_text(json.dumps(self._datos, ensure_ascii=False, indent=2), encoding="utf-8")


class FabricaRepositoriosJson(FabricaRepositoriosMemoria):
    """Carga el JSON en repositorios en memoria y persiste los horarios en el JSON."""

    def __init__(self, ruta: str | Path) -> None:
        super().__init__()
        self._ruta = Path(ruta)
        self._datos: dict[str, Any] = json.loads(self._ruta.read_text(encoding="utf-8"))
        self._cargar()
        self._horarios = RepositorioHorariosJson(self._ruta, self._datos, self.materias(),
                                                 self.paralelos(), self.docentes(), self.espacios())

    @property
    def periodo(self) -> str:
        return str(self._datos.get("configuracion", {}).get("periodo_academico", "2026-2027"))

    def _cargar(self) -> None:
        d = self._datos
        config = d.get("configuracion", {})
        for m in d.get("materias", []):
            self.materias().guardar(Materia(m["codigo"], m["nombre"], int(m["semestre"]),
                                            int(m.get("horas_semana", 3)),
                                            TipoEspacio.desde_texto(m.get("tipo_salon", "Aula")),
                                            m.get("area", "")))
        for p in d.get("profesores", []):
            docente = crear_usuario(Rol.DOCENTE, {  # Factory Method
                "id": p["id_profesor"], "nombre": p["nombre"], "materias": p.get("materias", []),
                "max_horas_semana": p.get("max_horas_semana", 40)})
            assert isinstance(docente, Docente)
            self.docentes().guardar(docente)
        for s in d.get("salones", []):
            self.espacios().guardar(crear_espacio(s["tipo_salon"], int(s["id_salon"]), s["nombre"],
                                                  int(s["capacidad"]), bool(s.get("disponibilidad", True))))
        if any(m.tipo_espacio is TipoEspacio.VIRTUAL for m in self.materias().listar()):
            self.espacios().guardar(AulaVirtual(ID_AULA_VIRTUAL))
        alumnos = int(config.get("estudiantes_por_paralelo", 40))
        for semestre in d.get("semestres", []):
            for i in range(int(semestre["paralelos"])):
                self.paralelos().guardar(Paralelo(int(semestre["numero"]), chr(65 + i), alumnos))
        # Clave opcional: [{"id": 1, "nombre": "...", "correo": "...", "paralelo": "1A"}]
        for e in d.get("estudiantes", []):
            estudiante = crear_usuario(Rol.ESTUDIANTE, e)  # Factory Method
            assert isinstance(estudiante, Estudiante)
            self.estudiantes().guardar(estudiante)
        for dia in config.get("dias", []):
            for inicio, fin in config.get("periodos", []):
                self.franjas().guardar(FranjaHoraria.desde_texto(dia, inicio, fin))
