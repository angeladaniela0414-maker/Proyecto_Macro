from __future__ import annotations

from datetime import time
from typing import Any, Callable, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, Response
from pydantic import BaseModel

from nucleo.aplicacion.fachada import GeneradorHorariosFacade, Ocupacion
from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.excepciones import (ChoqueHorarioError, DatoInvalidoError,
                                        ElementoNoEncontradoError, PermisoDenegadoError)
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.tiempo import Dia, FranjaHoraria
from nucleo.dominio.usuarios import Docente, Estudiante, Usuario

T = TypeVar("T")


class PeticionGenerar(BaseModel):
    semestre: int | None = None  # None = todos los semestres


class PeticionAsignar(BaseModel):
    materia: str
    paralelo: str
    docente: int
    espacio: int
    dia: str
    inicio: str
    fin: str


class PeticionMover(BaseModel):
    paralelo: str
    dia: str
    inicio: str
    nuevo_dia: str
    nuevo_inicio: str
    nuevo_espacio: int | None = None


def clase_a_dict(clase: ClaseAsignada) -> dict[str, Any]:
    return {
        "dia": clase.franja.dia.value,
        "inicio": f"{clase.franja.inicio:%H:%M}",
        "fin": f"{clase.franja.fin:%H:%M}",
        "materia": {"codigo": clase.materia.codigo, "nombre": clase.materia.nombre},
        "paralelo": clase.paralelo.codigo,
        "semestre": clase.paralelo.semestre,
        "docente": {"id": clase.docente.id, "nombre": clase.docente.nombre},
        "espacio": {"id": clase.espacio.id, "nombre": clase.espacio.nombre,
                    "tipo": clase.espacio.tipo.value},
    }


def espacio_a_dict(espacio: Espacio) -> dict[str, Any]:
    return {"id": espacio.id, "nombre": espacio.nombre, "tipo": espacio.tipo.value,
            "capacidad": espacio.capacidad, "disponible": espacio.disponible,
            "es_laboratorio": espacio.es_laboratorio}


def exigir_sesion(request: Request) -> None:
    """Todas las rutas de horarios requieren haber iniciado sesión."""
    if request.session.get("usuario_id") is None or not request.session.get("tipo_usuario"):
        raise HTTPException(status_code=401, detail="Inicia sesión primero.")


def _ejecutar(accion: Callable[[], T]) -> T:
    """Traduce excepciones del dominio a códigos HTTP (el dominio no sabe de HTTP)."""
    try:
        return accion()
    except PermisoDenegadoError as error:
        raise HTTPException(status_code=403, detail=str(error)) from error
    except ElementoNoEncontradoError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ChoqueHorarioError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except DatoInvalidoError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


def crear_router(fachada: GeneradorHorariosFacade, periodo_por_defecto: str) -> APIRouter:
    router = APIRouter(prefix="/api/horarios", tags=["horarios"], dependencies=[Depends(exigir_sesion)])

    def usuario_actual(request: Request) -> Usuario:
        id_usuario = request.session.get("usuario_id")
        rol = request.session.get("tipo_usuario")
        if id_usuario is None or not rol:
            raise HTTPException(status_code=401, detail="Inicia sesión primero.")
        return _ejecutar(lambda: fachada.usuario(rol, int(id_usuario)))

    def franjas_json() -> dict[str, Any]:
        """Días y filas horarias de la matriz semanal (a partir de las franjas registradas)."""
        franjas = fachada.franjas_base()
        dias = sorted({f.dia for f in franjas}, key=lambda d: d.orden)
        horas = sorted({(f.inicio, f.fin) for f in franjas})
        return {"dias": [d.value for d in dias],
                "franjas": [{"inicio": f"{i:%H:%M}", "fin": f"{f:%H:%M}"} for i, f in horas]}

    def lista(clases: tuple[ClaseAsignada, ...]) -> list[dict[str, Any]]:
        return [clase_a_dict(c) for c in clases]

    # ----------------------------------------------------------- consultas
    @router.get("/yo")
    def yo(request: Request) -> dict[str, Any]:
        """Datos del usuario de la sesión, para el saludo y 'mi horario'."""
        usuario = usuario_actual(request)
        datos: dict[str, Any] = {"id": usuario.id, "nombre": usuario.nombre, "rol": usuario.rol.value,
                                 "periodo": periodo_por_defecto}
        if isinstance(usuario, Estudiante):
            datos["paralelo"] = usuario.paralelo
        if isinstance(usuario, Docente):
            datos["max_horas_semana"] = usuario.max_horas_semana
        # La pantalla de consulta usa esto para saber si ofrecer todos los filtros.
        datos["consulta_completa"] = fachada.puede_consultar_todo(usuario)
        return datos

    @router.get("/catalogo")
    def catalogo() -> dict[str, Any]:
        """Listas para los filtros de la pantalla de consulta."""
        c = fachada.catalogo()
        return {
            "periodo": periodo_por_defecto,
            **franjas_json(),
            "semestres": sorted({p.semestre for p in c.paralelos}),
            "paralelos": [{"codigo": p.codigo, "semestre": p.semestre} for p in c.paralelos],
            "materias": [{"codigo": m.codigo, "nombre": m.nombre, "semestre": m.semestre} for m in c.materias],
            "docentes": [{"id": d.id, "nombre": d.nombre} for d in c.docentes],
            "espacios": [espacio_a_dict(e) for e in c.espacios],
        }

    @router.get("/consulta")
    def consulta(request: Request, semestre: int | None = None, paralelo: str | None = None,
                 materia: str | None = None, docente: int | None = None, espacio: int | None = None,
                 periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        """Filtros combinables. El núcleo limita el resultado a lo que el usuario puede ver:
        estudiante -> su paralelo; docente -> sus clases; gestión/administración -> todo."""
        usuario = usuario_actual(request)
        return lista(_ejecutar(lambda: fachada.consultar(
            usuario, periodo, semestre=semestre, paralelo=paralelo, codigo_materia=materia,
            id_docente=docente, id_espacio=espacio)))

    @router.get("/espacios")
    def espacios(request: Request, dia: str | None = None, hora: str | None = None,
                 periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        """Todos los espacios y, si se indica día y hora, si están ocupados en ese momento.
        `ocupado_por.clase` es null cuando el usuario no puede ver esa clase (no es suya)."""
        usuario = usuario_actual(request)
        ocupacion: dict[int, Ocupacion] = {}
        if dia and hora:
            try:
                ocupacion = fachada.ocupacion(usuario, periodo, Dia.desde_texto(dia), time.fromisoformat(hora))
            except (DatoInvalidoError, ValueError):
                ocupacion = {}  # p. ej. domingo: no hay clases
        respuesta = []
        for e in fachada.catalogo().espacios:
            fila = espacio_a_dict(e)
            ocupado = ocupacion.get(e.id)
            fila["ocupado_por"] = None if ocupado is None else {
                "fin": f"{ocupado.fin:%H:%M}",
                "clase": clase_a_dict(ocupado.clase) if ocupado.clase else None}
            respuesta.append(fila)
        return respuesta

    @router.get("/espacios/libres")
    def espacios_libres(dia: str, inicio: str, fin: str,
                        periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        franja = _ejecutar(lambda: FranjaHoraria.desde_texto(dia, inicio, fin))
        return [espacio_a_dict(e) for e in fachada.espacios_libres(periodo, franja)]

    @router.get("/mi-horario")
    def mi_horario(request: Request, periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        usuario = usuario_actual(request)
        return lista(_ejecutar(lambda: fachada.horario_de_usuario(periodo, usuario)))

    @router.get("/paralelos/{codigo}")
    def por_paralelo(codigo: str, request: Request, periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        return lista(_ejecutar(lambda: fachada.horario_de_paralelo(usuario_actual(request), periodo, codigo)))

    @router.get("/semestres/{semestre}")
    def por_semestre(semestre: int, request: Request, periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        return lista(_ejecutar(lambda: fachada.horario_de_semestre(usuario_actual(request), periodo, semestre)))

    @router.get("/docentes/{id_docente}")
    def por_docente(id_docente: int, request: Request, periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        return lista(_ejecutar(lambda: fachada.horario_de_docente(usuario_actual(request), periodo, id_docente)))

    @router.get("/laboratorios/{id_espacio}")
    def por_laboratorio(id_espacio: int, request: Request, periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        return lista(_ejecutar(lambda: fachada.horario_de_laboratorio(usuario_actual(request), periodo, id_espacio)))

    @router.get("/exportar/{vista}/{clave}")
    def exportar(vista: str, clave: str, request: Request, formato: str = "html",
                 periodo: str = periodo_por_defecto) -> Response:
        usuario = usuario_actual(request)
        contenido = _ejecutar(lambda: fachada.exportar(usuario, periodo, vista, clave, formato))
        if formato == "html":
            return HTMLResponse(contenido)
        tipo = "text/csv" if formato == "csv" else "text/plain"
        return PlainTextResponse(contenido, media_type=f"{tipo}; charset=utf-8")

    @router.get("/notificaciones")
    def notificaciones(request: Request) -> list[str]:
        usuario = usuario_actual(request)
        if isinstance(usuario, Estudiante):
            return list(fachada.notificaciones_de_paralelo(usuario.paralelo))
        return list(fachada.notificaciones_de_docente(usuario.id))

    # ------------------------------------------------------ gestión académica
    @router.get("/resumen")
    def resumen(request: Request, periodo: str = periodo_por_defecto) -> dict[str, Any]:
        """Datos para la pantalla 'Generar horarios': niveles, paralelos y franjas."""
        usuario = usuario_actual(request)
        semestres: dict[int, list[dict[str, Any]]] = {}
        for fila in _ejecutar(lambda: fachada.resumen(usuario, periodo)):
            semestres.setdefault(fila.paralelo.semestre, []).append(
                {"codigo": fila.paralelo.codigo, "clases": fila.clases, "horas": fila.horas})
        return {
            "periodo": periodo,
            **franjas_json(),
            "semestres": [{"semestre": n, "paralelos": p} for n, p in sorted(semestres.items())],
        }

    @router.get("/revision")
    def revision(request: Request, semestre: int | None = None) -> list[str]:
        usuario = usuario_actual(request)
        return _ejecutar(lambda: fachada.revisar_datos(usuario, semestre))

    @router.get("/alertas")
    def alertas(request: Request, periodo: str = periodo_por_defecto) -> list[str]:
        """Datos faltantes y materias con horas incompletas (los choques son imposibles)."""
        usuario = usuario_actual(request)
        return _ejecutar(lambda: fachada.alertas(usuario, periodo))

    @router.get("/docentes")
    def docentes(request: Request, periodo: str = periodo_por_defecto) -> list[dict[str, Any]]:
        """Docentes con sus materias habilitadas y la carga asignada en el período."""
        usuario = usuario_actual(request)
        materias = {m.codigo: m for m in fachada.catalogo().materias}
        return [{
            "id": c.docente.id, "nombre": c.docente.nombre, "correo": c.docente.correo,
            "materias": [{"codigo": cod, "nombre": materias[cod].nombre if cod in materias else cod}
                         for cod in sorted(c.docente.materias_habilitadas)],
            "horas_asignadas": c.horas_asignadas, "max_horas_semana": c.docente.max_horas_semana,
        } for c in _ejecutar(lambda: fachada.carga_docentes(usuario, periodo))]

    @router.get("/estudiantes")
    def estudiantes(request: Request, semestre: int | None = None,
                    paralelo: str | None = None) -> list[dict[str, Any]]:
        usuario = usuario_actual(request)
        semestre_de = {p.codigo: p.semestre for p in fachada.catalogo().paralelos}
        return [{"id": e.id, "nombre": e.nombre, "correo": e.correo, "paralelo": e.paralelo,
                 "semestre": semestre_de.get(e.paralelo)}
                for e in _ejecutar(lambda: fachada.estudiantes(usuario, semestre, paralelo))]

    @router.post("/generar")
    def generar(datos: PeticionGenerar, request: Request,
                periodo: str = periodo_por_defecto) -> dict[str, Any]:
        usuario = usuario_actual(request)
        if datos.semestre is None:
            resultado = _ejecutar(lambda: fachada.generar_todos(usuario, periodo))
        else:
            resultado = _ejecutar(lambda: fachada.generar_semestre(usuario, periodo, datos.semestre))
        return {"clases": len(resultado.horario), "completo": resultado.completo,
                "pendientes": [str(p) for p in resultado.pendientes]}

    @router.delete("/semestres/{semestre}")
    def descartar(semestre: int, request: Request, periodo: str = periodo_por_defecto) -> dict[str, int]:
        usuario = usuario_actual(request)
        return {"clases_retiradas": _ejecutar(lambda: fachada.descartar_semestre(usuario, periodo, semestre))}

    @router.post("/clases")
    def asignar(datos: PeticionAsignar, request: Request,
                periodo: str = periodo_por_defecto) -> dict[str, Any]:
        usuario = usuario_actual(request)
        clase = _ejecutar(lambda: fachada.asignar_clase(usuario, periodo, datos.materia, datos.paralelo,
                                                        datos.docente, datos.espacio, datos.dia,
                                                        datos.inicio, datos.fin))
        return clase_a_dict(clase)

    @router.post("/clases/mover")
    def mover(datos: PeticionMover, request: Request,
              periodo: str = periodo_por_defecto) -> dict[str, Any]:
        usuario = usuario_actual(request)
        clase = _ejecutar(lambda: fachada.mover_clase(usuario, periodo, datos.paralelo, datos.dia,
                                                      datos.inicio, datos.nuevo_dia, datos.nuevo_inicio,
                                                      datos.nuevo_espacio))
        return clase_a_dict(clase)

    @router.delete("/clases")
    def eliminar(paralelo: str, dia: str, inicio: str, request: Request,
                 periodo: str = periodo_por_defecto) -> dict[str, Any]:
        usuario = usuario_actual(request)
        return clase_a_dict(_ejecutar(lambda: fachada.eliminar_clase(usuario, periodo, paralelo, dia, inicio)))

    @router.post("/deshacer")
    def deshacer(request: Request, periodo: str = periodo_por_defecto) -> dict[str, str | None]:
        usuario = usuario_actual(request)
        return {"deshecho": _ejecutar(lambda: fachada.deshacer(usuario, periodo))}

    @router.post("/rehacer")
    def rehacer(request: Request, periodo: str = periodo_por_defecto) -> dict[str, str | None]:
        usuario = usuario_actual(request)
        return {"rehecho": _ejecutar(lambda: fachada.rehacer(usuario, periodo))}

    return router
