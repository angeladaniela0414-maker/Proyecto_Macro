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

# ---------------------------------------------------------------- acceso
@app.before_request
def proteger():
    if request.endpoint in (None, "static", "pagina_login", "api_login"):
        return None
    if "usuario" not in session:
        if request.path.startswith("/api/"):
            return jsonify(error="La sesión expiró. Vuelve a iniciar sesión."), 401
        return redirect(url_for("pagina_login"))
    return None


@app.get("/")
def pagina_login():
    if "usuario" in session:
        return redirect(url_for("pagina_panel"))
    return render_template("login.html")


@app.get("/panel")
def pagina_panel():
    return render_template("panel.html", **session["usuario"])


@app.get("/salir")
def salir():
    session.clear()
    return redirect(url_for("pagina_login"))


@app.post("/api/login")
def api_login():
    datos = request.get_json(silent=True) or {}
    correo = (datos.get("correo") or "").strip()
    clave = datos.get("clave") or ""
    if not correo or not clave:
        return jsonify(error="Escribe tu correo institucional y tu contraseña."), 400

    admin = db.consultar(
        f"SELECT id FROM dbo.Administrador WHERE correoInstitucional = ? AND [{CLAVE}] = ?",
        (correo, clave))
    if admin:
        session["usuario"] = {"nombre": "Administrador", "rol": "Administrador"}
        return jsonify(ok=True)

    gestor = db.consultar(
        f"""SELECT g.nombre, g.apellido FROM dbo.Gestion_Academica g
            JOIN dbo.Usuario u ON u.id = g.id
            WHERE u.correoInstitucional = ? AND u.[{CLAVE}] = ?""",
        (correo, clave))
    if gestor:
        g = gestor[0]
        session["usuario"] = {"nombre": f"{g['nombre']} {g['apellido']}", "rol": "Gestión académica"}
        return jsonify(ok=True)

    return jsonify(error="Correo o contraseña incorrectos."), 401
