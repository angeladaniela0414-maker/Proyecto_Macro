"""Portal de Gestión Académica ULEAM: login + CRUD de las tablas de BD_Gestion_Horario."""
import os

from flask import (Flask, abort, jsonify, redirect, render_template, request,
                   send_from_directory, session, url_for)
from werkzeug.exceptions import HTTPException

import conexion_db as db

PUERTO = 5000          
BASE = os.path.dirname(os.path.abspath(__file__))


app = Flask(__name__, template_folder="interfaz", static_folder=None)
app.secret_key = "cambia-esta-clave-secreta"


@app.route("/static/<path:filename>", endpoint="static")
def archivos(filename):
    """Sirve solo las carpetas css, js e img (nunca app.py ni conexion_db.py)."""
    if filename.split("/")[0] not in ("css", "js", "img"):
        abort(404)
    return send_from_directory(BASE, filename)


TABLAS = [
    "Estudiante", "Docente", "Gestion_Academica", "Administrador",
    "Facultad", "Carrera", "PeriodoAcademico", "Asignatura", "Salon",
    "Horario", "Tutoria", "TutoriaSolicitud", "Registro", "SolicitudClave",
]

VINCULADAS = {"Docente", "Estudiante", "Gestion_Academica"}
CLAVE = "contraseña"

