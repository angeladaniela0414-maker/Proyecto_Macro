from __future__ import annotations
import csv
import html
import io
from abc import ABC, abstractmethod
from typing import Callable, Sequence

from nucleo.dominio.clase import ClaseAsignada
from nucleo.dominio.espacios import Espacio
from nucleo.dominio.excepciones import DatoInvalidoError
from nucleo.dominio.horario import Horario
from nucleo.dominio.usuarios import Docente

class FormatoReporte(ABC):
    @property
    @abstractmethod
    def extension(self) -> str: ...

    @abstractmethod
    def renderizar(self, titulo: str, encabezados: Sequence[str],
                   filas: Sequence[Sequence[str]]) -> str: ...

class FormatoTexto(FormatoReporte):
    @property
    def extension(self) -> str:
        return "txt"

    def renderizar(self, titulo: str, encabezados: Sequence[str],
                   filas: Sequence[Sequence[str]]) -> str:
        if not filas:
            return f"{titulo}\n(sin clases)"
        anchos = [max(len(str(x)) for x in columna) for columna in zip(encabezados, *filas)]
        linea = lambda valores: " | ".join(str(v).ljust(a) for v, a in zip(valores, anchos))
        partes = [titulo, "=" * len(titulo), linea(encabezados), "-+-".join("-" * a for a in anchos)]
        partes += [linea(f) for f in filas]
        return "\n".join(partes)


class FormatoHTML(FormatoReporte):
    @property
    def extension(self) -> str:
        return "html"

    def renderizar(self, titulo: str, encabezados: Sequence[str],
                   filas: Sequence[Sequence[str]]) -> str:
        e = html.escape  # evita inyección de HTML con nombres raros
        cabecera = "".join(f"<th>{e(h)}</th>" for h in encabezados)
        cuerpo = "".join("<tr>" + "".join(f"<td>{e(str(v))}</td>" for v in f) + "</tr>" for f in filas)
        return (f"<h2>{e(titulo)}</h2>\n<table class=\"tabla\"><thead><tr>{cabecera}</tr></thead>"
                f"<tbody>{cuerpo}</tbody></table>")


class FormatoCSV(FormatoReporte):

    @property
    def extension(self) -> str:
        return "csv"

    def renderizar(self, titulo: str, encabezados: Sequence[str],
                   filas: Sequence[Sequence[str]]) -> str:
        salida = io.StringIO()
        escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
        escritor.writerow(encabezados)
        escritor.writerows(filas)
        return salida.getvalue()


_FORMATOS: dict[str, type[FormatoReporte]] = {"texto": FormatoTexto, "html": FormatoHTML, "csv": FormatoCSV}


def crear_formato(nombre: str) -> FormatoReporte:
    try:
        return _FORMATOS[nombre.strip().lower()]()
    except KeyError as error:
        raise DatoInvalidoError(f"Formato no soportado: {nombre!r}. Use: {', '.join(_FORMATOS)}") from error

_EXTRACTORES: dict[str, Callable[[ClaseAsignada], str]] = {
    "Día": lambda c: str(c.franja.dia),
    "Inicio": lambda c: f"{c.franja.inicio:%H:%M}",
    "Fin": lambda c: f"{c.franja.fin:%H:%M}",
    "Materia": lambda c: c.materia.nombre,
    "Paralelo": lambda c: c.paralelo.codigo,
    "Docente": lambda c: c.docente.nombre,
    "Espacio": lambda c: c.espacio.nombre,
}


class ReporteHorario(ABC):
    columnas: tuple[str, ...] = tuple(_EXTRACTORES)

    def __init__(self, horario: Horario, formato: FormatoReporte) -> None:
        self._horario = horario
        self._formato = formato  # <- el "puente" hacia la implementación

    def generar(self) -> str:
        filas = [[_EXTRACTORES[col](c) for col in self.columnas] for c in self._clases()]
        return self._formato.renderizar(self._titulo(), self.columnas, filas)

    @abstractmethod
    def _titulo(self) -> str: ...

    @abstractmethod
    def _clases(self) -> tuple[ClaseAsignada, ...]: ...


class ReporteParalelo(ReporteHorario):
    columnas = ("Día", "Inicio", "Fin", "Materia", "Docente", "Espacio")

    def __init__(self, horario: Horario, formato: FormatoReporte, codigo_paralelo: str) -> None:
        super().__init__(horario, formato)
        self._codigo = codigo_paralelo.strip().upper()

    def _titulo(self) -> str:
        return f"Horario del paralelo {self._codigo} - {self._horario.periodo}"

    def _clases(self) -> tuple[ClaseAsignada, ...]:
        return self._horario.clases_de_paralelo(self._codigo)


class ReporteSemestre(ReporteHorario):
    def __init__(self, horario: Horario, formato: FormatoReporte, semestre: int) -> None:
        super().__init__(horario, formato)
        self._semestre = semestre

    def _titulo(self) -> str:
        return f"Horario de {self._semestre}° semestre - {self._horario.periodo}"

    def _clases(self) -> tuple[ClaseAsignada, ...]:
        return self._horario.clases_de_semestre(self._semestre)


class ReporteDocente(ReporteHorario):
    columnas = ("Día", "Inicio", "Fin", "Materia", "Paralelo", "Espacio")

    def __init__(self, horario: Horario, formato: FormatoReporte, docente: Docente) -> None:
        super().__init__(horario, formato)
        self._docente = docente

    def _titulo(self) -> str:
        horas = self._horario.horas_de_docente(self._docente.id)
        return f"Horario de {self._docente.nombre} ({horas:g} h) - {self._horario.periodo}"

    def _clases(self) -> tuple[ClaseAsignada, ...]:
        return self._horario.clases_de_docente(self._docente.id)


class ReporteLaboratorio(ReporteHorario):
    columnas = ("Día", "Inicio", "Fin", "Materia", "Paralelo", "Docente")

    def __init__(self, horario: Horario, formato: FormatoReporte, laboratorio: Espacio) -> None:
        if not laboratorio.es_laboratorio:
            raise DatoInvalidoError(f"{laboratorio.nombre} no es un laboratorio.")
        super().__init__(horario, formato)
        self._laboratorio = laboratorio

    def _titulo(self) -> str:
        return f"Ocupación de {self._laboratorio.nombre} - {self._horario.periodo}"

    def _clases(self) -> tuple[ClaseAsignada, ...]:
        return self._horario.clases_de_espacio(self._laboratorio.id)
