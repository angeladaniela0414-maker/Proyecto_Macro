import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware
from db import obtener_conexion

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
SESSION_SECRET = os.getenv("SESSION_SECRET")
if not SESSION_SECRET:
    raise RuntimeError("Falta SESSION_SECRET en el archivo .env")

app = FastAPI(title="Sistema de Gestión de Horarios")
app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    same_site="lax",
    https_only=False,
    max_age=None,
)
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

sys.path.insert(0, str(BASE_DIR.parent))
from nucleo.infraestructura.arranque import crear_fachada  
from nucleo.infraestructura.configuracion import Configuracion  
from nucleo.presentacion.api_horarios import crear_router  

app.include_router(crear_router(crear_fachada(), Configuracion().periodo))

class DatosLogin(BaseModel):
    correo: str
    contrasena: str

PAGINAS = {
    "estudiante-inicio": ("estudiante-inicio.html", "Estudiante"),
    "estudiante-horario": ("estudiante-horario.html", "Estudiante"),
    "estudiante-consulta": ("estudiante-consulta.html", "Estudiante"),
    "estudiante-salones": ("estudiante-salones.html", "Estudiante"),
    "docente-inicio": ("docente-inicio.html", "Docente"),
    "docente-horario": ("docente-horario.html", "Docente"),
    "docente-consulta": ("docente-consulta.html", "Docente"),
    "docente-salones": ("docente-salones.html", "Docente"),
    "gestion-inicio": ("gestion-inicio.html", "Gestion Academica"),
    "gestion-generar": ("gestion-generar.html", "Gestion Academica"),
    "gestion-consulta": ("gestion-consulta.html", "Gestion Academica"),
    "gestion-docentes": ("gestion-docentes.html", "Gestion Academica"),
    "gestion-estudiantes": ("gestion-estudiantes.html", "Gestion Academica"),
    "gestion-salones": ("gestion-salones.html", "Gestion Academica"),
}
PAGINA_INICIAL = {
    "Estudiante": "/estudiante-inicio",
    "Docente": "/docente-inicio",
    "Gestion Academica": "/gestion-inicio",
}
