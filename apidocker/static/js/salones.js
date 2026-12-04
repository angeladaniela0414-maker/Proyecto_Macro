(async () => {
  const { $, el, llamar, consulta, avisarError } = Portal;
  const NOMBRES_TIPO = {
    Aula: "Aula", Laboratorio: "Laboratorio", Laboratorio_redes: "Laboratorio de redes", Aula_virtual: "Aula virtual",
  };
  let espacios = [];

  const tipoElegido = () => $("filtroTipo").value;
  const delTipo = (e) => !tipoElegido() || e.tipo === tipoElegido();

  function estado(e) {
    if (e.tipo === "Aula_virtual") return el("span", { class: "etiqueta", texto: "En línea" });
    if (!e.disponible) return el("span", { class: "etiqueta peligro", texto: "No disponible" });
    const o = e.ocupado_por;
    if (o && o.clase) {
      return el("span", { class: "etiqueta aviso", texto: `Ocupado: ${o.clase.materia.nombre} (${o.clase.paralelo}) hasta ${o.fin}` });
    }
    if (o) return el("span", { class: "etiqueta aviso", texto: `Ocupado hasta ${o.fin}` });
    return el("span", { class: "etiqueta ok", texto: "Libre" });
  }

  const conVista = Boolean($("tarjetaVista"));

  async function verSalon(e) {
    const clases = await llamar("/consulta" + consulta({ espacio: e.id }));
    await Portal.mostrarVista(`Horario de ${e.nombre}`, clases,
      { mostrar: ["paralelo", "docente"], vacio: "Este salón no tiene clases asignadas." });
  }

  function pintarTabla() {
    const filas = espacios.filter(delTipo).map((e) => el("tr", {},
      el("td", { texto: e.nombre }),
      el("td", { texto: NOMBRES_TIPO[e.tipo] || e.tipo }),
      el("td", { texto: e.tipo === "Aula_virtual" ? "—" : String(e.capacidad) }),
      el("td", {}, estado(e)),
      conVista && el("td", {}, el("button", {
        type: "button", class: "btn btn-chico", texto: "Ver",
        onclick: () => verSalon(e).catch(avisarError),
      }))));
    $("tablaSalones").replaceChildren(...filas);
    $("sinSalones").hidden = filas.length > 0;
  }

  async function buscarLibres(evento) {
    evento.preventDefault();
    const datos = new FormData($("formLibres"));
    $("errorLibres").hidden = true;
    try {
      const libres = (await llamar("/espacios/libres" + consulta({
        dia: datos.get("dia"), inicio: datos.get("inicio"), fin: datos.get("fin"),
      }))).filter(delTipo);
      $("resultadoLibres").replaceChildren(
        el("p", { class: "suave", style: "margin:14px 0 8px", texto: libres.length
          ? `${libres.length} salones libres el ${datos.get("dia")} de ${datos.get("inicio")} a ${datos.get("fin")}:`
          : "No hay salones libres en esa franja." }),
        el("div", { class: "lista-chips" }, ...libres.map((e) =>
          el("span", { class: "etiqueta ok", texto: `${e.nombre} · ${NOMBRES_TIPO[e.tipo] || e.tipo} · ${e.capacidad} puestos` }))));
    } catch (error) {
      $("errorLibres").textContent = error.message;
      $("errorLibres").hidden = false;
      $("resultadoLibres").replaceChildren();
    }
  }

  try {
    espacios = await llamar("/espacios" + consulta({ dia: Portal.diaDeHoy(), hora: Portal.horaActual() }));
    const tipos = [...new Set(espacios.map((e) => e.tipo))];
    $("filtroTipo").replaceChildren(el("option", { value: "", texto: "Todos los tipos" }),
      ...tipos.map((t) => el("option", { value: t, texto: NOMBRES_TIPO[t] || t })));
    $("filtroTipo").addEventListener("change", () => {
      pintarTabla();
      if ($("resultadoLibres").childElementCount) $("formLibres").requestSubmit();
    });
    $("formLibres").addEventListener("submit", buscarLibres);

    const hoy = Portal.diaDeHoy();
    if ([...$("formLibres").dia.options].some((o) => o.value === hoy)) $("formLibres").dia.value = hoy;
    pintarTabla();
  } catch (error) {
    avisarError(error);
  }
})();
