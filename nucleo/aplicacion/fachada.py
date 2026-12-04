from __future__ import annotations

from dataclasses import dataclass

from nucleo.aplicacion.builder import HorarioBuilder
from nucleo.aplicacion.comandos import (AsignarClase, Comando, DescartarSemestre, EliminarClase, HistorialComandos, MoverClase)
from nucleo.aplicacion.generador import GeneradorHorarios, ResultadoGeneracion
from nucleo.aplicacion.notificaciones import (BandejaNotificaciones, NotificadorDocentes, NotificadorEstudiantes)
from nucleo.aplicacion.reportes import (ReporteDocente, ReporteHorario, ReporteLaboratorio, ReporteParalelo, ReporteSemestre, crear_formato)
from datetime import time
from nucleo.dominio.academico import Materia, Paralelo
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.excepciones import DatoInvalidoError, ElementoNoEncontradoError
from nucleo.dominio.horario import Horario
from nucleo.dominio.repositorios import FabricaRepositorios
from nucleo.dominio.tiempo import Dia, FranjaHoraria
from nucleo.aplicacion.fabrica_usuarios import crear_usuario, rol_desde_texto
from nucleo.dominio.usuarios import Docente, Estudiante, Permiso, Rol, Usuario, exigir_permiso


@dataclass(frozen=True)
class ResumenParalelo:

    paralelo: Paralelo
    clases: int
    horas: float


@dataclass(frozen=True)
class Catalogo:

    paralelos: tuple[Paralelo, ...]
    materias: tuple[Materia, ...]
    docentes: tuple[Docente, ...]
    espacios: tuple[Espacio, ...]


@dataclass(frozen=True)
class CargaDocente:

    docente: Docente
    horas_asignadas: float


@dataclass(frozen=True)
class Ocupacion:

    fin: time
    clase: ClaseAsignada | None


class GeneradorHorariosFacade:
    def __init__(self, repositorios: FabricaRepositorios,
                 generador: GeneradorHorarios | None = None,
                 bandeja: BandejaNotificaciones | None = None) -> None:
        self._repos = repositorios
        self._generador = generador or GeneradorHorarios()
        self._bandeja = bandeja or BandejaNotificaciones()
        self._observadores = [NotificadorDocentes(self._bandeja), NotificadorEstudiantes(self._bandeja)]
        self._horarios: dict[str, Horario] = {}
        self._historiales: dict[str, HistorialComandos] = {}

    def revisar_datos(self, solicitante: Usuario, semestre: int | None = None) -> list[str]:
        exigir_permiso(solicitante, Permiso.GENERAR_HORARIOS)
        return self._faltantes(semestre)

    def _faltantes(self, semestre: int | None) -> list[str]:
        faltantes: list[str] = []
        paralelos = (self._repos.paralelos().listar() if semestre is None
                     else self._repos.paralelos().listar_por_semestre(semestre))
        if not paralelos:
            faltantes.append("No hay paralelos registrados.")
        if not self._repos.franjas().listar():
            faltantes.append("No hay franjas horarias registradas.")
        semestres = {p.semestre for p in paralelos}
        materias = [m for m in self._repos.materias().listar() if m.semestre in semestres]
        if paralelos and not materias:
            faltantes.append("No hay materias para los semestres elegidos.")
        docentes = self._repos.docentes().listar()
        espacios = self._repos.espacios().listar()
        for materia in materias:
            if not any(d.puede_dictar(materia) for d in docentes):
                faltantes.append(f"{materia.codigo}: sin docente habilitado.")
            if not any(e.admite(materia) for e in espacios):
                faltantes.append(f"{materia.codigo}: no hay espacio de tipo {materia.tipo_espacio.value}.")
        return faltantes

    def generar_semestre(self, solicitante: Usuario, periodo: str, semestre: int) -> ResultadoGeneracion:
        exigir_permiso(solicitante, Permiso.GENERAR_HORARIOS)
        anterior = self._cargar(periodo)
        otros = [c for c in anterior.clases if c.paralelo.semestre != semestre]
        builder = HorarioBuilder(periodo).con_clases_base(otros).solo_semestre(semestre)
        return self._generar(builder, periodo, semestre)

    def generar_todos(self, solicitante: Usuario, periodo: str) -> ResultadoGeneracion:
        exigir_permiso(solicitante, Permiso.GENERAR_HORARIOS)
        return self._generar(HorarioBuilder(periodo), periodo, None)

    def _generar(self, builder: HorarioBuilder, periodo: str, semestre: int | None) -> ResultadoGeneracion:
        repos = self._repos
        paralelos = repos.paralelos().listar() if semestre is None else repos.paralelos().listar_por_semestre(semestre)
        if not paralelos:
            raise DatoInvalidoError("No hay paralelos registrados para generar.")
        materias = repos.materias().listar() if semestre is None else repos.materias().listar_por_semestre(semestre)
        pendientes = self._generador.generar(builder, paralelos, materias, repos.docentes().listar(),
                                             repos.espacios().listar(), repos.franjas().listar())
        horario = builder.construir()
        self._activar(horario)
        horario.publicar(semestre)
        repos.horarios().guardar(horario)
        return ResultadoGeneracion(horario, pendientes)

    def consultar(self, solicitante: Usuario, periodo: str, *, semestre: int | None = None,
                  paralelo: str | None = None, codigo_materia: str | None = None,
                  id_docente: int | None = None, id_espacio: int | None = None) -> tuple[ClaseAsignada, ...]:
        def cumple(c: ClaseAsignada) -> bool:
            return ((semestre is None or c.paralelo.semestre == semestre)
                    and (paralelo is None or c.paralelo.codigo == paralelo.strip().upper())
                    and (codigo_materia is None or c.materia.codigo == codigo_materia)
                    and (id_docente is None or c.docente.id == id_docente)
                    and (id_espacio is None or c.espacio.id == id_espacio))
        visibles = solicitante.clases_visibles(self._cargar(periodo))
        return tuple(c for c in visibles if cumple(c))

    def puede_consultar_todo(self, usuario: Usuario) -> bool:
        return usuario.puede(Permiso.CONSULTAR_TODOS_LOS_HORARIOS)

    def horario_de_usuario(self, periodo: str, usuario: Usuario) -> tuple[ClaseAsignada, ...]:
        return usuario.clases_visibles(self._cargar(periodo))

    def horario_de_paralelo(self, solicitante: Usuario, periodo: str, codigo: str) -> tuple[ClaseAsignada, ...]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        self._repos.paralelos().obtener(codigo)
        return self._cargar(periodo).clases_de_paralelo(codigo)

    def horario_de_semestre(self, solicitante: Usuario, periodo: str, semestre: int) -> tuple[ClaseAsignada, ...]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        return self._cargar(periodo).clases_de_semestre(semestre)

    def horario_de_docente(self, solicitante: Usuario, periodo: str, id_docente: int) -> tuple[ClaseAsignada, ...]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        self._repos.docentes().obtener(id_docente)
        return self._cargar(periodo).clases_de_docente(id_docente)

    def horario_de_laboratorio(self, solicitante: Usuario, periodo: str, id_espacio: int) -> tuple[ClaseAsignada, ...]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        espacio = self._repos.espacios().obtener(id_espacio)
        if not espacio.es_laboratorio:
            raise DatoInvalidoError(f"{espacio.nombre} no es un laboratorio.")
        return self._cargar(periodo).clases_de_espacio(id_espacio)

    def exportar(self, solicitante: Usuario, periodo: str, vista: str, clave: str | int, formato: str = "texto") -> str:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        horario = self._cargar(periodo)
        fmt = crear_formato(formato)
        reporte: ReporteHorario
        if vista == "paralelo":
            self._repos.paralelos().obtener(str(clave))
            reporte = ReporteParalelo(horario, fmt, str(clave))
        elif vista == "semestre":
            reporte = ReporteSemestre(horario, fmt, int(clave))
        elif vista == "docente":
            reporte = ReporteDocente(horario, fmt, self._repos.docentes().obtener(int(clave)))
        elif vista == "laboratorio":
            reporte = ReporteLaboratorio(horario, fmt, self._repos.espacios().obtener(int(clave)))
        else:
            raise DatoInvalidoError(f"Vista desconocida: {vista!r}")
        return reporte.generar()

    def resumen(self, solicitante: Usuario, periodo: str) -> list[ResumenParalelo]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        horario = self._cargar(periodo)
        filas = []
        for paralelo in self._repos.paralelos().listar():
            clases = horario.clases_de_paralelo(paralelo.codigo)
            filas.append(ResumenParalelo(paralelo, len(clases), sum(c.duracion_horas for c in clases)))
        return filas

    def alertas(self, solicitante: Usuario, periodo: str) -> list[str]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_TODOS_LOS_HORARIOS)
        avisos = self._faltantes(None)
        horario = self._cargar(periodo)
        for paralelo in self._repos.paralelos().listar():
            clases = horario.clases_de_paralelo(paralelo.codigo)
            if not clases:
                avisos.append(f"{paralelo.codigo}: todavía no tiene horario generado.")
                continue
            for materia in self._repos.materias().listar_por_semestre(paralelo.semestre):
                horas = sum(c.duracion_horas for c in clases if c.materia == materia)
                if horas < materia.horas_semana:
                    avisos.append(f"{paralelo.codigo} · {materia.nombre}: {horas:g} de "
                                  f"{materia.horas_semana} h asignadas.")
        return avisos

    def carga_docentes(self, solicitante: Usuario, periodo: str) -> list[CargaDocente]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_PERSONAS)
        horario = self._cargar(periodo)
        return [CargaDocente(d, horario.horas_de_docente(d.id)) for d in self._repos.docentes().listar()]

    def estudiantes(self, solicitante: Usuario, semestre: int | None = None,
                    paralelo: str | None = None) -> list[Estudiante]:
        exigir_permiso(solicitante, Permiso.CONSULTAR_PERSONAS)
        semestre_de = {p.codigo: p.semestre for p in self._repos.paralelos().listar()}
        return [e for e in self._repos.estudiantes().listar()
                if (paralelo is None or e.paralelo == paralelo.strip().upper())
                and (semestre is None or semestre_de.get(e.paralelo) == semestre)]
    def franjas_base(self) -> list[FranjaHoraria]:
        return self._repos.franjas().listar()

    def catalogo(self) -> Catalogo:
        return Catalogo(tuple(self._repos.paralelos().listar()), tuple(self._repos.materias().listar()),
                        tuple(self._repos.docentes().listar()), tuple(self._repos.espacios().listar()))

    def espacios_libres(self, periodo: str, franja: FranjaHoraria) -> list[Espacio]:
        horario = self._cargar(periodo)
        return [e for e in self._repos.espacios().listar()
                if e.es_fisico and e.disponible and horario.espacio_libre(e.id, franja)]

    def ocupacion(self, solicitante: Usuario, periodo: str, dia: Dia, hora: time) -> dict[int, Ocupacion]:
        horario = self._cargar(periodo)
        visibles = set(solicitante.clases_visibles(horario))
        return {c.espacio.id: Ocupacion(c.franja.fin, c if c in visibles else None)
                for c in horario.clases_en(dia, hora) if c.espacio.es_fisico}

    def usuario(self, rol: str | Rol, id_usuario: int) -> Usuario:
        rol = rol_desde_texto(rol)
        if rol is Rol.DOCENTE:
            return self._repos.docentes().obtener(id_usuario)
        if rol is Rol.ESTUDIANTE:
            return self._repos.estudiantes().obtener(id_usuario)
        nombres = {Rol.ADMINISTRADOR: "Administración", Rol.GESTION_ACADEMICA: "Gestión académica"}
        return crear_usuario(rol, {"id": id_usuario, "nombre": nombres[rol]})

    def asignar_clase(self, solicitante: Usuario, periodo: str, codigo_materia: str,
                      codigo_paralelo: str, id_docente: int, id_espacio: int,
                      dia: str, inicio: str, fin: str) -> ClaseAsignada:
        clase = ClaseAsignada(
            self._repos.materias().obtener(codigo_materia),
            self._repos.paralelos().obtener(codigo_paralelo),
            self._repos.docentes().obtener(id_docente),
            self._repos.espacios().obtener(id_espacio),
            FranjaHoraria.desde_texto(dia, inicio, fin),
        )
        self._ejecutar(solicitante, periodo, AsignarClase(self._cargar(periodo), clase))
        return clase

    def buscar_clase(self, periodo: str, codigo_paralelo: str, dia: str, inicio: str) -> ClaseAsignada:
        dia_buscado = Dia.desde_texto(dia)
        for clase in self._cargar(periodo).clases_de_paralelo(codigo_paralelo):
            if clase.franja.dia == dia_buscado and f"{clase.franja.inicio:%H:%M}" == inicio[:5]:
                return clase
        raise ElementoNoEncontradoError(f"No hay clase de {codigo_paralelo} el {dia} a las {inicio}.")

    def eliminar_clase(self, solicitante: Usuario, periodo: str, codigo_paralelo: str,
                       dia: str, inicio: str) -> ClaseAsignada:
        clase = self.buscar_clase(periodo, codigo_paralelo, dia, inicio)
        self._ejecutar(solicitante, periodo, EliminarClase(self._cargar(periodo), clase))
        return clase

    def mover_clase(self, solicitante: Usuario, periodo: str, codigo_paralelo: str,
                    dia: str, inicio: str, nuevo_dia: str, nuevo_inicio: str,
                    id_espacio_nuevo: int | None = None) -> ClaseAsignada:
        clase = self.buscar_clase(periodo, codigo_paralelo, dia, inicio)
        nueva_franja = clase.franja.trasladar(Dia.desde_texto(nuevo_dia), nuevo_inicio)
        espacio = self._repos.espacios().obtener(id_espacio_nuevo) if id_espacio_nuevo is not None else None
        comando = MoverClase(self._cargar(periodo), clase, nueva_franja, espacio)
        self._ejecutar(solicitante, periodo, comando)
        return comando.clase_nueva

    def descartar_semestre(self, solicitante: Usuario, periodo: str, semestre: int) -> int:
        comando = DescartarSemestre(self._cargar(periodo), semestre)
        self._ejecutar(solicitante, periodo, comando)
        return comando.cantidad

    def deshacer(self, solicitante: Usuario, periodo: str) -> str | None:
        exigir_permiso(solicitante, Permiso.GENERAR_HORARIOS)
        comando = self._historial(periodo).deshacer()
        if comando is not None:
            self._repos.horarios().guardar(self._cargar(periodo))
        return comando.descripcion if comando else None

    def rehacer(self, solicitante: Usuario, periodo: str) -> str | None:
        exigir_permiso(solicitante, Permiso.GENERAR_HORARIOS)
        comando = self._historial(periodo).rehacer()
        if comando is not None:
            self._repos.horarios().guardar(self._cargar(periodo))
        return comando.descripcion if comando else None

    def _ejecutar(self, solicitante: Usuario, periodo: str, comando: Comando) -> None:
        exigir_permiso(solicitante, Permiso.GENERAR_HORARIOS)
        self._historial(periodo).ejecutar(comando)
        self._repos.horarios().guardar(self._cargar(periodo))

    def notificaciones_de_docente(self, id_docente: int) -> tuple[str, ...]:
        return self._bandeja.de(BandejaNotificaciones.clave_docente(id_docente))

    def notificaciones_de_paralelo(self, codigo: str) -> tuple[str, ...]:
        return self._bandeja.de(BandejaNotificaciones.clave_paralelo(codigo))

    def _cargar(self, periodo: str) -> Horario:
        if periodo not in self._horarios:
            horario = self._repos.horarios().obtener(periodo) or Horario(periodo)
            self._activar(horario)
        return self._horarios[periodo]

    def _activar(self, horario: Horario) -> None:
        for observador in self._observadores:
            horario.suscribir(observador)
        self._horarios[horario.periodo] = horario
        self._historiales[horario.periodo] = HistorialComandos()

    def _historial(self, periodo: str) -> HistorialComandos:
        self._cargar(periodo)
        return self._historiales[periodo]
