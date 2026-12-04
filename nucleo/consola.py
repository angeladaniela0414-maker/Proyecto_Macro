from __future__ import annotations

from nucleo.aplicacion.fachada import GeneradorHorariosFacade
from nucleo.aplicacion.generador import ResultadoGeneracion
from nucleo.dominio.excepciones import ErrorDominio
from nucleo.dominio.usuarios import GestorAcademico
from nucleo.infraestructura.arranque import crear_fabrica_repositorios
from nucleo.infraestructura.configuracion import Configuracion
from nucleo.infraestructura.json_legado import FabricaRepositoriosJson

OPCIONES = """
===== HORARIOS ULEAM (núcleo POO) =====
1. Generar todos los semestres     2. Generar un semestre
3. Horario de un paralelo          4. Horario de un semestre
5. Horario de un docente           6. Ocupación de un laboratorio
7. Exportar a HTML / CSV           8. Mover una clase
9. Deshacer último cambio          10. Revisar datos faltantes
0. Salir"""


def _mostrar_resultado(resultado: ResultadoGeneracion) -> None:
    print(f"Clases en el horario: {len(resultado.horario)}")
    if resultado.completo:
        print("Horario completo y sin choques.")
    for pendiente in resultado.pendientes:
        print("PENDIENTE:", pendiente)


def main() -> None:
    repos = crear_fabrica_repositorios()
    periodo = repos.periodo if isinstance(repos, FabricaRepositoriosJson) else Configuracion().periodo
    fachada = GeneradorHorariosFacade(repos)
    gestor = GestorAcademico(0, "Gestión académica (consola)")

    while True:
        print(OPCIONES)
        opcion = input("Opción: ").strip()
        try:
            if opcion == "1":
                _mostrar_resultado(fachada.generar_todos(gestor, periodo))
            elif opcion == "2":
                _mostrar_resultado(fachada.generar_semestre(gestor, periodo, int(input("Semestre: "))))
            elif opcion == "3":
                print(fachada.exportar(gestor, periodo, "paralelo", input("Paralelo (ej. 1A): ").upper()))
            elif opcion == "4":
                print(fachada.exportar(gestor, periodo, "semestre", int(input("Semestre: "))))
            elif opcion == "5":
                for d in repos.docentes().listar():
                    print(f"  {d.id}. {d.nombre}")
                print(fachada.exportar(gestor, periodo, "docente", int(input("ID docente: "))))
            elif opcion == "6":
                for e in repos.espacios().listar():
                    if e.es_laboratorio:
                        print(f"  {e.id}. {e.nombre}")
                print(fachada.exportar(gestor, periodo, "laboratorio", int(input("ID laboratorio: "))))
            elif opcion == "7":
                vista = input("Vista (paralelo/semestre/docente/laboratorio): ").strip().lower()
                clave = input("Código o ID: ").strip().upper()
                formato = input("Formato (html/csv): ").strip().lower()
                archivo = f"horario_{vista}_{clave}.{formato}"
                with open(archivo, "w", encoding="utf-8-sig") as salida:
                    salida.write(fachada.exportar(gestor, periodo, vista, clave, formato))
                print("Guardado en", archivo)
            elif opcion == "8":
                clase = fachada.mover_clase(gestor, periodo, input("Paralelo: "), input("Día actual: "),
                                            input("Hora de inicio actual (HH:MM): "),
                                            input("Nuevo día: "), input("Nueva hora de inicio (HH:MM): "))
                print("Movida:", clase)
            elif opcion == "9":
                print("Deshecho:", fachada.deshacer(gestor, periodo) or "nada que deshacer")
            elif opcion == "10":
                faltantes = fachada.revisar_datos(gestor)
                print("\n".join(faltantes) if faltantes else "Datos completos para generar.")
            elif opcion == "0":
                break
            else:
                print("Opción no válida.")
        except (ErrorDominio, ValueError) as error:
            print("No se pudo:", error)


if __name__ == "__main__":
    main()
