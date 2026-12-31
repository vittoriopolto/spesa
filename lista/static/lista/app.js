"use strict";
{
  const $ = (id) => document.getElementById(id);
  const QUANTITA_MAX = 999;
  const SUGGERIMENTI_MAX = 3;

  // --- Memoria del telefono: se non è disponibile l'app funziona lo stesso ---
  const memoria = {
    leggi(nome, predefinito) {
      try { return JSON.parse(localStorage.getItem(nome)) ?? predefinito; } catch { return predefinito; }
    },
    scrivi(nome, valore) {
      try { localStorage.setItem(nome, JSON.stringify(valore)); } catch {}
    },
  };

  // --- Stato ---
  let { voci, prodotti, categorie, categoria_di: categoriaDi } = JSON.parse($("stato").textContent);
  let inSpesa = memoria.leggi("spesa-in-corso", false);
  let aperto = false;
  let quanti = 1;
  let scelta = null; // categoria scelta a mano per la cosa che si sta aggiungendo

  // Stesse regole di pulisci(), pulisci_nota() e chiave() in models.py
  const pulisci = (nome) => {
    const n = nome.trim().replace(/\s+/g, " ");
    return n.slice(0, 1).toUpperCase() + n.slice(1);
  };
  const chiave = (nome) => pulisci(nome).toLowerCase();
  const senzaAccenti = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const pulisciNota = (nota) => (nota || "").trim().replace(/\s+/g, " ");
  // Una riga si riconosce da nome e nota: lo stesso prodotto può starci più volte.
  const stessa = (a, b) =>
    chiave(a.nome) === chiave(b.nome) &&
    pulisciNota(a.nota).toLowerCase() === pulisciNota(b.nota).toLowerCase();
  const trova = (riga) => voci.find((v) => stessa(v, riga));

  const noto = (nome) => prodotti.find((p) => chiave(p) === chiave(nome));
  const ALTRO = "altro";
  const categoria = (nome) => {
    const codice = categoriaDi[noto(nome)];
    return categorie.some(([c]) => c === codice) ? codice : ALTRO;
  };

  // --- Azioni: subito sullo schermo, poi al server. Senza rete aspettano in coda. ---
  let coda = memoria.leggi("spesa-coda", []);
  let invio = false;
  let versione = 0; // cambia a ogni azione: scarta le risposte ormai vecchie

  const applica = (a) => {
    const voce = a.nome && trova(a);
    if (a.azione === "metti") {
      if (voce) Object.assign(voce, { quantita: a.quantita, presa: false });
      else {
        if (!noto(a.nome)) prodotti.push(pulisci(a.nome));
        voci.unshift({ nome: noto(a.nome), nota: pulisciNota(a.nota), quantita: a.quantita, presa: false });
      }
    }
    if (a.categoria && noto(a.nome)) categoriaDi[noto(a.nome)] = a.categoria;
    if (a.azione === "quantita" && voce) voce.quantita = a.quantita;
    if (a.azione === "segna" && voce) voce.presa = a.presa;
    if (a.azione === "cancella") voci = voci.filter((v) => v !== voce);
    if (a.azione === "finisci") {
      // "nomi": azioni rimaste in coda da prima che ci fossero le note.
      const finite = a.voci || a.nomi.map((nome) => ({ nome }));
      voci = voci.filter((v) => !(v.presa && finite.some((f) => stessa(f, v))));
    }
  };

  const esegui = (azione) => {
    versione++;
    applica(azione);
    coda.push(azione);
    memoria.scrivi("spesa-coda", coda);
    disegna();
    invia();
  };

  const avvisa = (testo) => {
    $("avviso").textContent = testo || "";
    $("avviso").hidden = !testo;
  };

  const ricevi = (stato) => {
    ({ voci, prodotti, categorie, categoria_di: categoriaDi } = stato);
    disegna();
  };

  const chiedi = async (url, opzioni) => {
    const risposta = await fetch(url, { ...opzioni, signal: AbortSignal.timeout(12000) });
    if (risposta.status === 403) {
      // Pagina rimasta aperta troppo a lungo: la coda è salvata e riparte dopo la ricarica.
      location.reload();
      return new Promise(() => {});
    }
    if (!risposta.ok && risposta.status !== 400) throw new Error(risposta.status);
    return risposta;
  };

  async function invia() {
    if (invio) return;
    invio = true;
    try {
      while (coda.length) {
        const risposta = await chiedi("/api/azione/", {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRFToken": $("csrf").value },
          body: JSON.stringify(coda[0]),
        });
        coda.shift();
        memoria.scrivi("spesa-coda", coda);
        if (!coda.length) {
          if (!risposta.ok) {
            await aggiorna(); // azione rifiutata: torna allo stato vero
            continue;
          }
          const partenza = versione;
          const stato = await risposta.json();
          if (versione === partenza) ricevi(stato);
        }
      }
      avvisa();
    } catch {
      avvisa("Sei senza rete: continua pure, salvo tutto appena torna.");
      setTimeout(invia, 5000);
    } finally {
      invio = false;
    }
    // Un'azione arrivata mentre si leggeva l'ultima risposta.
    if (coda.length && $("avviso").hidden) invia();
  }

  // Le modifiche fatte da un altro telefono.
  async function aggiorna() {
    if (coda.length || document.hidden) return;
    const partenza = versione;
    try {
      const risposta = await chiedi("/api/stato/");
      const stato = await risposta.json();
      if (versione === partenza) ricevi(stato);
    } catch {}
  }

  // --- Disegno ---
  const icona = (nome) => {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#i-" + nome);
    svg.setAttribute("aria-hidden", "true");
    svg.append(use);
    return svg;
  };
  const el = (tag, classe, ...figli) => {
    const e = document.createElement(tag);
    if (classe) e.className = classe;
    e.append(...figli);
    return e;
  };
  const tasto = (classe, descrizione, premuto, ...figli) => {
    const b = el("button", classe, ...figli);
    b.type = "button";
    if (descrizione) b.setAttribute("aria-label", descrizione);
    b.onclick = premuto;
    return b;
  };

  const riga = (v) => {
    const { nome: n, nota } = v;
    const intero = nota ? `${n}, ${nota}` : n;
    // Mentre si prepara l'elenco, toccando il nome si cambia categoria.
    const nome = v.presa || inSpesa
      ? el("span", "nome", n)
      : tasto("nome", `Cambia categoria: ${intero}`, () => scegliCategoria(n), n);
    if (nota) nome.append(el("small", "", nota));
    const numero = () => el("span", "numero", "×" + v.quantita);
    if (v.presa) {
      return el("li", "presa", nome, numero(),
        el("span", "stato", icona("ok"), "Preso"),
        tasto("rimetti", `Rimetti in lista ${intero}`,
          () => esegui({ azione: "segna", nome: n, nota, presa: false }), icona("rimetti"), "Rimetti"));
    }
    if (inSpesa) {
      return el("li", "", nome, numero(),
        tasto("ce", `C'è: ${intero}`,
          () => esegui({ azione: "segna", nome: n, nota, presa: true }), icona("ok"), "C'è"));
    }
    const cambia = (d) => () => esegui({ azione: "quantita", nome: n, nota, quantita: v.quantita + d });
    const meno = tasto("", `Meno ${intero}`, cambia(-1), icona("meno"));
    const piu = tasto("", `Più ${intero}`, cambia(1), icona("piu"));
    meno.disabled = v.quantita <= 1;
    piu.disabled = v.quantita >= QUANTITA_MAX;
    return el("li", "", nome,
      el("div", "quantita", meno, el("output", "", String(v.quantita)), piu),
      tasto("togli", `Cancella ${intero}`, () => conferma(`Vuoi cancellare «${n}»${nota ? ` (${nota})` : ""} dall'elenco?`, "Cancella",
        () => esegui({ azione: "cancella", nome: n, nota }), true), icona("x")));
  };

  const gruppo = (titolo, righe) => {
    const h2 = el("h2", "", titolo, el("span", "", String(righe.length)));
    return el("section", "", h2, el("ul", "", ...righe.map(riga)));
  };

  function disegna() {
    const mancano = voci.filter((v) => !v.presa);
    const prese = voci.filter((v) => v.presa);

    $("aggiungi").hidden = inSpesa;
    $("aggiungi").setAttribute("aria-expanded", aperto);
    $("aggiungi").replaceChildren(icona(aperto ? "x" : "piu"), aperto ? "Chiudi" : "Aggiungi");
    $("modo").replaceChildren(...(inSpesa ? [icona("ok"), "Finisci spesa"] : ["Inizia spesa"]));
    $("modo").disabled = !inSpesa && !mancano.length;
    $("pannello").hidden = inSpesa || !aperto;

    $("conto").textContent =
      !voci.length ? ""
      : !mancano.length ? "Preso tutto"
      : inSpesa || prese.length ? `${mancano.length} da prendere su ${voci.length}`
      : voci.length === 1 ? "1 articolo" : `${voci.length} articoli`;
    $("vuoto").hidden = voci.length > 0;

    // Ridisegnando le righe il tasto attivo sparisce: lo ritrova per chi usa la tastiera.
    const attivo = $("elenco").contains(document.activeElement) && document.activeElement.getAttribute("aria-label");
    $("elenco").replaceChildren(
      ...categorie
        .map(([codice, titolo]) => [titolo, mancano.filter((v) => categoria(v.nome) === codice)])
        .concat([["Fatto ✅", prese]])
        .filter(([, righe]) => righe.length)
        .map(([titolo, righe]) => gruppo(titolo, righe)),
    );
    if (attivo) $("elenco").querySelector(`[aria-label="${CSS.escape(attivo)}"]`)?.focus({ preventScroll: true });
    disegnaPannello();
  }

  function disegnaPannello() {
    $("quanti").textContent = quanti;
    $("meno").disabled = quanti <= 1;
    $("piu").disabled = quanti >= QUANTITA_MAX;

    const testo = pulisci($("nome").value);
    if ([...$("categoria").options].map((o) => o.value + o.text).join() !== categorie.map((c) => c.join("")).join()) {
      $("categoria").replaceChildren(...categorie.map(([codice, titolo]) => new Option(titolo, codice)));
    }
    $("categoria").value = scelta || categoria(testo);
    const cercato = senzaAccenti(testo);
    const box = $("suggerimenti");
    if (!testo || prodotti.some((p) => chiave(p) === chiave(testo))) return box.replaceChildren();

    // Prima i nomi che iniziano così, poi quelli con una parola che inizia così.
    const inizio = [], parola = [];
    for (const p of [...prodotti].sort((a, b) => a.localeCompare(b, "it"))) {
      const n = senzaAccenti(p);
      if (n.startsWith(cercato)) inizio.push([p, 0]);
      else if (n.includes(" " + cercato)) parola.push([p, n.indexOf(" " + cercato) + 1]);
    }
    const scegli = (nome) => () => {
      $("nome").value = nome;
      scelta = null; // un prodotto già noto ha la sua
      disegnaPannello();
      $("nome").focus();
    };
    const trovati = [...inizio, ...parola].slice(0, SUGGERIMENTI_MAX).map(([p, da]) => {
      const a = da + testo.length;
      const b = tasto("", "", scegli(p), el("span", "", p.slice(0, da), el("b", "", p.slice(da, a)), p.slice(a)));
      const righe = voci.filter((v) => chiave(v.nome) === chiave(p));
      const totale = righe.reduce((somma, v) => somma + (v.presa ? 0 : v.quantita), 0);
      if (righe.length) b.append(el("small", "", totale ? `in lista ×${totale}` : "già preso"));
      return b;
    });
    if (!trovati.length) {
      trovati.push(tasto("", "", () => metti(), el("span", "", "Nuovo articolo: ", el("b", "", testo))));
    }
    box.replaceChildren(...trovati);
  }

  // --- Popup di conferma ---
  let seConfermato;
  function conferma(domanda, si, azione, pericolo) {
    $("domanda").textContent = domanda;
    $("si").textContent = si;
    $("si").className = pericolo ? "pericolo" : "vai";
    seConfermato = azione;
    $("popup").showModal();
  }
  $("no").onclick = () => $("popup").close();
  $("si").onclick = () => {
    $("popup").close();
    seConfermato();
  };
  $("popup").onclick = (e) => { if (e.target === $("popup")) $("popup").close(); };

  // --- Cambiare categoria a una cosa in elenco ---
  function scegliCategoria(nome) {
    $("scelta-titolo").textContent = `Dove metto «${nome}»?`;
    $("scelta-categorie").replaceChildren(...categorie.map(([codice, titolo]) => {
      const b = tasto("", "", () => {
        $("scelta").close();
        if (codice !== categoria(nome)) esegui({ azione: "categoria", nome, categoria: codice });
      }, titolo);
      b.setAttribute("aria-pressed", codice === categoria(nome));
      return b;
    }));
    $("scelta").showModal();
  }
  $("scelta-chiudi").onclick = () => $("scelta").close();
  $("scelta").onclick = (e) => { if (e.target === $("scelta")) $("scelta").close(); };

  // --- Aggiungere ---
  function metti() {
    const nome = pulisci($("nome").value);
    if (nome) {
      const nota = pulisciNota($("nota").value);
      // Se la stessa cosa con la stessa nota c'è già da prendere, le quantità si sommano.
      const voce = trova({ nome, nota });
      const totale = quanti + (voce && !voce.presa ? voce.quantita : 0);
      $("nome").value = $("nota").value = "";
      const quantita = Math.min(totale, QUANTITA_MAX);
      const azione = { azione: "metti", nome, nota, quantita };
      if (scelta) azione.categoria = scelta;
      quanti = 1;
      scelta = null;
      esegui(azione);
      mostra(nome);
    }
    $("nome").focus();
  }
  // Porta la categoria della cosa appena aggiunta subito sotto i tasti.
  function mostra(nome) {
    const titolo = categorie.find(([codice]) => codice === categoria(nome))[1];
    const sezione = [...$("elenco").children].find((s) => s.querySelector("h2").firstChild.data === titolo);
    const alto = document.querySelector(".alto").offsetHeight;
    scrollTo({ top: sezione.getBoundingClientRect().top + scrollY - alto });
  }
  $("pannello").onsubmit = (e) => { e.preventDefault(); metti(); };
  $("nome").oninput = () => {
    if (!$("nome").value.trim()) scelta = null;
    disegnaPannello();
  };
  $("categoria").onchange = () => { scelta = $("categoria").value; };
  // La casella resta attiva, così la tastiera del telefono non va e viene.
  for (const id of ["meno", "piu", "suggerimenti"]) $(id).onmousedown = (e) => e.preventDefault();
  $("meno").onclick = () => { quanti--; disegnaPannello(); };
  $("piu").onclick = () => { quanti++; disegnaPannello(); };
  $("aggiungi").onclick = () => {
    aperto = !aperto;
    disegna();
    if (aperto) $("nome").focus();
  };

  // --- Inizia e finisci spesa ---
  const cambiaModo = (valore) => {
    inSpesa = valore;
    aperto = false;
    memoria.scrivi("spesa-in-corso", inSpesa);
    disegna();
    scrollTo({ top: 0 });
  };
  $("modo").onclick = () => {
    if (!inSpesa) return cambiaModo(true);
    const prese = voci.filter((v) => v.presa).map(({ nome, nota }) => ({ nome, nota }));
    if (!prese.length) return cambiaModo(false);
    const mancano = voci.length - prese.length;
    conferma(
      (prese.length === 1 ? "Tolgo dall'elenco la cosa presa" : `Tolgo dall'elenco le ${prese.length} cose prese`) +
      (mancano === 0 ? "." : mancano === 1 ? ". Quella che manca resta in lista." : `. Le ${mancano} che mancano restano in lista.`),
      "Finisci",
      () => { esegui({ azione: "finisci", voci: prese }); cambiaModo(false); },
    );
  };

  // --- Giorno e notte ---
  const radice = document.documentElement;
  const mostraTema = () => {
    const notte = radice.dataset.tema === "notte";
    $("tema").replaceChildren(icona(notte ? "sole" : "luna"));
    $("tema").setAttribute("aria-label", notte ? "Passa alla modalità giorno" : "Passa alla modalità notte");
    document.querySelector("meta[name=theme-color]").content = notte ? "#10172a" : "#1b2a4e";
  };
  $("tema").onclick = () => {
    radice.dataset.tema = radice.dataset.tema === "notte" ? "giorno" : "notte";
    try { localStorage.setItem("spesa-tema", radice.dataset.tema); } catch {}
    mostraTema();
  };

  // --- Avvio ---
  coda.forEach(applica); // azioni rimaste in attesa dall'ultima volta
  mostraTema();
  disegna();
  invia();
  setInterval(aggiorna, 10000);
  document.addEventListener("visibilitychange", aggiorna);
  addEventListener("online", invia);
}
