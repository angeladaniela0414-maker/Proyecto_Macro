from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
from typing import Sequence
from nucleo.aplicacion.builder import HorarioBuilder
from nucleo.dominio.academico import Materia, Paralelo
from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.horario import Horario
from nucleo.dominio.tiempo import Dia, FranjaHoraria
from nucleo.dominio.usuarios import Docente


@dataclass(frozen=True)
class Pendiente:

    paralelo: str
    codigo_materia: str
    nombre_materia: str
    horas: int
    motivo: str

    def __str__(self) -> str:
        return f"{self.paralelo} | {self.codigo_materia} {self.nombre_materia} | {self.horas} h | {self.motivo}"


@dataclass(frozen=True)
class ResultadoGeneracion:
    horario: Horario
    pendientes: tuple[Pendiente, ...]

    @property
    def completo(self) -> bool:
        return not self.pendientes


def dividir_en_sesiones(horas: int, maximo: int = 3) -> list[int]:
    sesiones: list[int] = []
    restante = horas
    while restante > 0:
        if restante in (2, 4):
            duracion = 2
        elif restante < maximo:
            duracion = restante
        else:
            duracion = maximo
        sesiones.append(duracion)
        restante -= duracion
    return sesiones


def opciones_de_sesiones(horas: int, maximo: int = 3) -> list[list[int]]:
    opciones = [dividir_en_sesiones(horas, maximo)]
    if maximo > 2:
        alternativa = dividir_en_sesiones(horas, 2)
        if alternativa not in opciones:
            opciones.append(alternativa)
    return opciones


def bloques_candidatos(franjas: Sequence[FranjaHoraria], duracion: int) -> list[FranjaHoraria]:
    por_dia: dict[Dia, list[FranjaHoraria]] = defaultdict(list)
    for franja in franjas:
        por_dia[franja.dia].append(franja)

    bloques: list[FranjaHoraria] = []
    for dia in sorted(por_dia, key=lambda d: d.orden):
        lista = sorted(por_dia[dia], key=lambda f: f.inicio)
        for i, franja in enumerate(lista):
            bloque, j = franja, i
            while bloque.duracion_horas < duracion and j + 1 < len(lista) and bloque.es_contigua_a(lista[j + 1]):
                j += 1
                bloque = bloque.unir(lista[j])
            if bloque.duracion_horas == duracion:
                bloques.append(bloque)
    return bloques


class GeneradorHorarios:
    def __init__(self, max_horas_por_sesion: int = 3) -> None:
        self._max_horas = max_horas_por_sesion

    def generar(self, builder: HorarioBuilder, paralelos: Sequence[Paralelo],
                materias: Sequence[Materia], docentes: Sequence[Docente],
                espacios: Sequence[Espacio], franjas: Sequence[FranjaHoraria]) -> tuple[Pendiente, ...]:
        tareas = [(p, m) for p in paralelos for m in materias if m.semestre == p.semestre]
        tareas.sort(key=lambda t: self._dificultad(t[1], docentes, espacios))

        pendientes: list[Pendiente] = []
        for paralelo, materia in tareas:
            motivo = self._asignar_materia(builder, paralelo, materia, docentes, espacios, franjas)
            if motivo is not None:
                pendientes.append(Pendiente(paralelo.codigo, materia.codigo, materia.nombre,
                                            materia.horas_semana, motivo))
        return tuple(pendientes)

    @staticmethod
    def _dificultad(materia: Materia, docentes: Sequence[Docente],
                    espacios: Sequence[Espacio]) -> tuple[int, int, int]:
        n_docentes = sum(1 for d in docentes if d.puede_dictar(materia))
        n_espacios = sum(1 for e in espacios if e.admite(materia))
        return (n_espacios, n_docentes, -materia.horas_semana)

    def _asignar_materia(self, builder: HorarioBuilder, paralelo: Paralelo, materia: Materia,
                         docentes: Sequence[Docente], espacios: Sequence[Espacio],
                         franjas: Sequence[FranjaHoraria]) -> str | None:
        habilitados = [d for d in docentes if d.puede_dictar(materia)]
        if not habilitados:
            return "No hay docente habilitado para la materia."
        aptos = [e for e in espacios
                 if e.disponible and e.admite(materia) and e.capacidad >= paralelo.estudiantes]
        if not aptos:
            return f"No hay espacio disponible de tipo {materia.tipo_espacio.value}."

        habilitados.sort(key=lambda d: builder.horas_de_docente(d.id))
        aptos.sort(key=lambda e: e.capacidad)
        for sesiones in opciones_de_sesiones(materia.horas_semana, self._max_horas):
            for docente in habilitados:
                clases = self._ubicar_sesiones(builder, paralelo, materia, docente, aptos, franjas, sesiones)
                if clases is not None:
                    for clase in clases:
                        builder.agregar_clase(clase)
                    return None
        return "No hay franjas libres que cumplan todas las reglas."

    def _ubicar_sesiones(self, builder: HorarioBuilder, paralelo: Paralelo, materia: Materia,
                         docente: Docente, espacios: Sequence[Espacio],
                         franjas: Sequence[FranjaHoraria],
                         sesiones: Sequence[int]) -> list[ClaseAsignada] | None:
        ubicadas: list[ClaseAsignada] = []
        for duracion in sesiones:
            dias_usados = {c.franja.dia for c in ubicadas}
            mejor: ClaseAsignada | None = None
            mejor_puntaje: tuple | None = None
            for bloque in bloques_candidatos(franjas, duracion):
                if bloque.dia in dias_usados:
                    continue
                for espacio in espacios:
                    clase = ClaseAsignada(materia, paralelo, docente, espacio, bloque)
                    if builder.primer_error(clase, ubicadas) is None:
                        puntaje = self._puntaje(builder, ubicadas, clase)
                        if mejor_puntaje is None or puntaje < mejor_puntaje:
                            mejor, mejor_puntaje = clase, puntaje
                        break
            if mejor is None:
                return None
            ubicadas.append(mejor)
        return ubicadas

    @staticmethod
    def _puntaje(builder: HorarioBuilder, ubicadas: Sequence[ClaseAsignada],
                 clase: ClaseAsignada) -> tuple:

        dia = clase.franja.dia
        horas_dia = builder.horas_de_paralelo_en(clase.paralelo.codigo, dia)
        horas_dia += sum(c.duracion_horas for c in ubicadas if c.franja.dia == dia)
        return (horas_dia, clase.franja.inicio, dia.orden)
