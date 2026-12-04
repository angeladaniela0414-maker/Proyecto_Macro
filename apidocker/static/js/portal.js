const Portal = (() => {
  const API = "/api/horarios";
  const ORDEN_DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"];
  const $ = (id) => document.getElementById(id);


  function el(etiqueta, atributos = {}, ...hijos) {
    const nodo = document.createElement(etiqueta);
    for (const [clave, valor] of Object.entries(atributos)) {
      if (valor === null || valor === undefined || valor === false) continue;
      if (clave === "texto") nodo.textContent = valor;
      else if (clave.startsWith("on")) nodo.addEventListener(clave.slice(2), valor);
      else nodo.setAttribute(clave, valor === true ? "" : valor);
    }
    for (const hijo of hijos) {
      if (hijo !== null && hijo !== undefined && hijo !== false) nodo.append(hijo);
    }
    return nodo;
  }

  async function llamar(ruta, opciones = {}) {
    const respuesta = await fetch(API + ruta, {
      credentials: "same-origin",
      cache: "no-store",
      headers: { "Content-Type": "application/json" },
      ...opciones,
    });
    if (respuesta.status === 401) {
      window.location.replace("/");
      throw new Error("La sesión expiró.");
    }
    const datos = await respuesta.json().catch(() => null);
    if (!respuesta.ok) {
      const detalle = datos && datos.detail;
      throw new Error(typeof detalle === "string" ? detalle : "No se pudo completar la operación.");
    }
    return datos;
  }


  function consulta(parametros) {
    const p = new URLSearchParams();
    for (const [clave, valor] of Object.entries(parametros)) {
      if (valor !== null && valor !== undefined && valor !== "") p.set(clave, valor);
    }
    const texto = p.toString();
    return texto ? `?${texto}` : "";
  }

  function mostrarMensaje(tipo, texto, detalles = []) {
    const clases = { ok: "alerta alerta-ok", error: "alerta alerta-error", aviso: "alerta alerta-aviso" };
    const lista = detalles.length
      ? el("ul", { style: "margin:6px 0 0 18px" }, ...detalles.map((d) => el("li", { texto: d })))
      : null;
    const cerrar = el("button", {
      type: "button", class: "btn-cerrar", "aria-label": "Cerrar",
      onclick: () => $("mensajes").replaceChildren(),
    }, "×");
    $("mensajes").replaceChildren(
      el("div", { class: clases[tipo], role: tipo === "error" ? "alert" : "status", style: "margin-bottom:16px" },
        el("div", {}, el("strong", { texto }), lista), cerrar));
  }

  const avisarError = (error) => mostrarMensaje("error", error.message);


  function diaDeHoy() {
    return ORDEN_DIAS[(new Date().getDay() + 6) % 7]; 
  }

  function horaActual() {
    const ahora = new Date();
    return `${String(ahora.getHours()).padStart(2, "0")}:${String(ahora.getMinutes()).padStart(2, "0")}`;
  }

  function horasDe(clases) {
    const minutos = (h) => Number(h.slice(0, 2)) * 60 + Number(h.slice(3, 5));
    return clases.reduce((total, c) => total + (minutos(c.fin) - minutos(c.inicio)) / 60, 0);
  }

  const ordenarClases = (clases) =>
    [...clases].sort((a, b) => ORDEN_DIAS.indexOf(a.dia) - ORDEN_DIAS.indexOf(b.dia) || a.inicio.localeCompare(b.inicio));


  const ICONOS = {
    paralelo: ["fa-solid fa-users", (c) => `Paralelo ${c.paralelo}`],
    docente: ["fa-solid fa-user-tie", (c) => c.docente.nombre],
    espacio: ["fa-solid fa-door-open", (c) => c.espacio.nombre],
  };

  function bloqueClase(c, mostrar) {

    const partible = { style: "white-space:normal;overflow-wrap:anywhere" };
    return el("div", { class: "bloque-clase" },
      el("strong", { texto: c.materia.nombre }),
      el("div", { class: "meta" },
        el("span", {}, el("i", { class: "fa-regular fa-clock" }), `${c.inicio}–${c.fin}`),
        ...mostrar.map((dato) => el("span", partible, el("i", { class: ICONOS[dato][0] }), ICONOS[dato][1](c)))));
  }


  function pintarMatriz(contenedor, clases, rejilla, { mostrar = ["docente", "espacio"], vacio = "No hay clases para mostrar." } = {}) {
    if (!clases.length) {
      contenedor.replaceChildren(el("div", { class: "horario-estado", texto: vacio }));
      return;
    }
    const franjas = rejilla.franjas;
    const dias = ORDEN_DIAS.filter((d) => rejilla.dias.includes(d) || clases.some((c) => c.dia === d));
    const hoy = diaDeHoy();

    const empiezan = new Map(); 
    const fuera = [];
    for (const c of ordenarClases(clases)) {
      const fila = franjas.findIndex((f) => f.inicio === c.inicio);
      if (fila === -1 || !dias.includes(c.dia)) { fuera.push(c); continue; }
      const clave = `${c.dia}|${fila}`;
      empiezan.set(clave, [...(empiezan.get(clave) || []), c]);
    }
    const filasQueOcupa = (c, fila) => {
      let n = 0;
      for (let j = fila; j < franjas.length && franjas[j].fin <= c.fin; j++) n++;
      return Math.max(n, 1);
    };


    const cubiertas = new Map(); 
    for (const [clave, lista] of empiezan) {
      const [dia, fila] = [clave.split("|")[0], Number(clave.split("|")[1])];
      for (const c of lista) {
        for (let j = fila; j < fila + filasQueOcupa(c, fila); j++) {
          cubiertas.set(`${dia}|${j}`, (cubiertas.get(`${dia}|${j}`) || 0) + 1);
        }
      }
    }
    const conRowspan = [...cubiertas.values()].every((veces) => veces === 1);

    const saltar = new Set();
    const cuerpo = franjas.map((f, i) => {
      const celdas = [el("td", { class: "franja", texto: `${f.inicio}–${f.fin}` })];
      for (const dia of dias) {
        const clave = `${dia}|${i}`;
        if (saltar.has(clave)) continue;
        const claseHoy = dia === hoy ? "hoy" : null;
        const lista = empiezan.get(clave);
        if (lista && conRowspan) {
          const filas = filasQueOcupa(lista[0], i);
          for (let j = i + 1; j < i + filas; j++) saltar.add(`${dia}|${j}`);
          celdas.push(el("td", { rowspan: String(filas), class: claseHoy }, bloqueClase(lista[0], mostrar)));
        } else if (lista) {
          celdas.push(el("td", { class: claseHoy }, ...lista.map((c) => bloqueClase(c, mostrar))));
        } else if (cubiertas.has(clave)) {
          celdas.push(el("td", { class: claseHoy })); 
        } else {
          celdas.push(el("td", { class: ["libre", claseHoy].filter(Boolean).join(" "), texto: "—" }));
        }
      }
      return el("tr", {}, ...celdas);
    });

    const tabla = el("table", { class: "horario-tabla" },
      el("thead", {}, el("tr", {}, el("th", { texto: "Hora" }),
        ...dias.map((d) => el("th", { class: d === hoy ? "hoy" : null, texto: d })))),
      el("tbody", {}, ...cuerpo));
    const extra = fuera.length
      ? el("div", { style: "margin-top:12px" },
          el("p", { class: "suave", texto: "Clases fuera de las franjas registradas:" }),
          ...fuera.map((c) => el("div", { style: "margin-top:6px" }, el("strong", { texto: `${c.dia} ` }), bloqueClase(c, mostrar))))
      : null;
    contenedor.replaceChildren(el("div", { class: "horario-caja" }, tabla), extra ?? "");
  }



  async function mostrarVista(titulo, clases, opciones = {}) {
    const rejilla = await catalogo();
    $("tituloVista").textContent = `${titulo} · ${clases.length} clases`;
    pintarMatriz($("vistaHorario"), clases, rejilla, opciones);
    $("tarjetaVista").hidden = false;
    $("tarjetaVista").scrollIntoView({ behavior: "smooth", block: "start" });
  }


  let promesaYo = null;
  const yo = () => (promesaYo ??= llamar("/yo"));
  let promesaCatalogo = null;
  const catalogo = () => (promesaCatalogo ??= llamar("/catalogo"));

  async function pintarPerfil() {
    const usuario = await yo();
    const poner = (selector, texto) => document.querySelectorAll(selector).forEach((n) => (n.textContent = texto));
    const esPersona = ["Docente", "Estudiante"].includes(usuario.rol);
    poner("[data-usuario-nombre]", usuario.nombre);
    poner("[data-impresion-nombre]", usuario.nombre);
    poner("[data-usuario-nombre-corto]", esPersona ? usuario.nombre.split(" ")[0] : usuario.nombre);
    poner("[data-usuario-inicial]", usuario.nombre.charAt(0).toUpperCase());
    poner("[data-periodo]", usuario.periodo);
  }

  function habilitarImpresion(hayClases) {
    document.querySelectorAll("[data-requiere-bloques]").forEach((b) => (b.disabled = !hayClases));
  }

  const normalizar = (texto) => texto.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  function activarBuscador() {
    const buscador = $("buscador");
    if (!buscador) return;
    buscador.addEventListener("input", () => {
      const buscado = normalizar(buscador.value.trim());
      document.querySelectorAll(".bloque-clase, .tabla tbody tr, .item, .evento").forEach((nodo) => {
        nodo.style.display = !buscado || normalizar(nodo.textContent).includes(buscado) ? "" : "none";
      });
    });
  }

  function activarInterfaz() {
    document.querySelectorAll("[data-imprimir]").forEach((b) => b.addEventListener("click", () => window.print()));
    $("btnMenu")?.addEventListener("click", () => document.body.classList.toggle("menu-abierto"));
    $("velo")?.addEventListener("click", () => document.body.classList.remove("menu-abierto"));
    activarBuscador();

    pintarPerfil().catch((e) => mostrarMensaje("error",
      `No se encontraron tus datos en el sistema de horarios: ${e.message}`));
  }

  activarInterfaz();

  return {
    $, el, llamar, consulta, mostrarMensaje, avisarError, diaDeHoy, horaActual, horasDe,
    ordenarClases, pintarMatriz, mostrarVista, yo, catalogo, habilitarImpresion, ORDEN_DIAS,
  };
})();
