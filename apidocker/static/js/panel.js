(async () => {
  const { $, el, llamar, avisarError } = Portal;
  try {
    const [docentes, estudiantes, catalogo, resumen, alertas] = await Promise.all([
      llamar("/docentes"), llamar("/estudiantes"), Portal.catalogo(), llamar("/resumen"), llamar("/alertas"),
    ]);
    const kpi = (nombre, valor) => document.querySelectorAll(`[data-kpi="${nombre}"]`).forEach((n) => (n.textContent = valor));
    kpi("docentes", docentes.length);
    kpi("estudiantes", estudiantes.length);
    kpi("salones", catalogo.espacios.filter((e) => e.tipo !== "Aula_virtual" && e.disponible).length);
    kpi("bloques", resumen.semestres.flatMap((s) => s.paralelos).reduce((total, p) => total + p.clases, 0));
    kpi("alertas", alertas.length);


    $("listaConflictos").replaceChildren(...(alertas.length
      ? alertas.map((a) => el("div", { class: "item" }, el("p", { texto: a })))
      : [el("div", { class: "vacio" }, el("i", { class: "fa-regular fa-circle-check" }),
          "Sin alertas: todos los paralelos tienen su horario completo.")]));
  } catch (error) {
    avisarError(error);
  }
})();
