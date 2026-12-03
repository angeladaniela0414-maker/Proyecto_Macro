"""Núcleo (lógica de negocio) del generador de horarios ULEAM.

Capas:
    dominio         -> reglas del negocio puras (no dependen de nada externo).
    aplicacion      -> casos de uso: generar, consultar, modificar horarios.
    infraestructura -> detalles técnicos: Supabase, JSON, memoria, configuración.
    presentacion    -> API (FastAPI) y consola; solo traducen peticiones al núcleo.

Regla de dependencias: las flechas apuntan hacia adentro
(presentacion -> aplicacion -> dominio <- infraestructura).
"""
