// Docentes (gestión académica): materias habilitadas, carga semanal y horario de cada uno.

(async () => {
  const { $, el, llamar, avisarError } = Portal;

  function carga(d) {
    const texto = `${d.horas_asignadas} / ${d.max_horas_semana} h`;
    if (!d.horas_asignadas) return el("span", { class: "etiqueta aviso", texto: `Sin clases (máx. ${d.max_horas_semana} h)` });
    return el("span", { class: "etiqueta ok", texto });
  }

  async function verDocente(d) {
    const clases = await llamar(`/docentes/${d.id}`);
    await Portal.mostrarVista(`Horario de ${d.nombre}`, clases,
      { mostrar: ["paralelo", "espacio"], vacio: "Este docente todavía no tiene clases asignadas." });
  }

  try {
    const docentes = await llamar("/docentes");
    const filas = docentes.map((d) => el("tr", {},
      el("td", {}, el("strong", { texto: d.nombre })),
      el("td", { texto: d.correo || "—" }),
      el("td", {}, d.materias.length
        ? el("div", { class: "lista-chips" }, ...d.materias.map((m) => el("span", { class: "etiqueta", title: m.codigo, texto: m.nombre })))
        : el("span", { class: "etiqueta peligro", texto: "Ninguna" })),
      el("td", {}, carga(d)),
      el("td", {}, el("button", {
        type: "button", class: "btn btn-chico", texto: "Ver horario",
        onclick: () => verDocente(d).catch(avisarError),
      }))));
    $("tablaDocentes").replaceChildren(...filas);
    $("sinDocentes").hidden = filas.length > 0;
  } catch (error) {
    avisarError(error);
  }
})();
