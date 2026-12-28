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
  let { voci, prodotti } = JSON.parse($("stato").textContent);
  let inSpesa = memoria.leggi("spesa-in-corso", false);
  let aperto = false;
  let quanti = 1;

  // Stesse regole di pulisci() e chiave() in models.py
  const pulisci = (nome) => {
    const n = nome.trim().replace(/\s+/g, " ");
    return n.slice(0, 1).toUpperCase() + n.slice(1);
  };
  const chiave = (nome) => pulisci(nome).toLowerCase();
  const senzaAccenti = (t) => t.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
  const trova = (nome) => voci.find((v) => chiave(v.nome) === chiave(nome));

  // --- Azioni: subito sullo schermo, poi al server. Senza rete aspettano in coda. ---
  let coda = memoria.leggi("spesa-coda", []);
  let invio = false;
  let versione = 0; // cambia a ogni azione: scarta le risposte ormai vecchie

  const applica = (a) => {
    const voce = a.nome && trova(a.nome);
    if (a.azione === "metti") {
      if (voce) Object.assign(voce, { quantita: a.quantita, presa: false });
      else {
        const noto = prodotti.find((p) => chiave(p) === chiave(a.nome));
        if (!noto) prodotti.push(pulisci(a.nome));
        voci.unshift({ nome: noto || pulisci(a.nome), quantita: a.quantita, presa: false });
      }
    }
    if (a.azione === "quantita" && voce) voce.quantita = a.quantita;
    if (a.azione === "segna" && voce) voce.presa = a.presa;
    if (a.azione === "cancella") voci = voci.filter((v) => v !== voce);
    if (a.azione === "finisci") voci = voci.filter((v) => !(v.presa && a.nomi.includes(v.nome)));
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
    ({ voci, prodotti } = stato);
    disegna();
  };

  const chiedi = async (url, opzioni) => {
    const risposta = await fetch(url, { ...opzioni, signal: AbortSignal.timeout(12000) });
    if (risposta.status === 401 || risposta.status === 403) {
      // Accesso scaduto: la coda resta salvata e riparte dopo l'ingresso.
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
    const nome = el("span", "nome", v.nome);
    const numero = () => el("span", "numero", "×" + v.quantita);
    if (v.presa) {
      return el("li", "presa", nome, numero(),
        el("span", "stato", icona("ok"), "Preso"),
        tasto("rimetti", `Rimetti in lista ${v.nome}`,
          () => esegui({ azione: "segna", nome: v.nome, presa: false }), icona("rimetti"), "Rimetti"));
    }
    if (inSpesa) {
      return el("li", "", nome, numero(),
        tasto("ce", `C'è: ${v.nome}`,
          () => esegui({ azione: "segna", nome: v.nome, presa: true }), icona("ok"), "C'è"));
    }
    const cambia = (d) => () => esegui({ azione: "quantita", nome: v.nome, quantita: v.quantita + d });
    const meno = tasto("", `Meno ${v.nome}`, cambia(-1), icona("meno"));
    const piu = tasto("", `Più ${v.nome}`, cambia(1), icona("piu"));
    meno.disabled = v.quantita <= 1;
    piu.disabled = v.quantita >= QUANTITA_MAX;
    return el("li", "", nome,
      el("div", "quantita", meno, el("output", "", String(v.quantita)), piu),
      tasto("togli", `Cancella ${v.nome}`, () => conferma(`Vuoi cancellare «${v.nome}» dall'elenco?`, "Cancella",
        () => esegui({ azione: "cancella", nome: v.nome }), true), icona("x")));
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
    $("elenco").replaceChildren(...[...mancano, ...prese].map(riga));
    if (attivo) $("elenco").querySelector(`[aria-label="${CSS.escape(attivo)}"]`)?.focus({ preventScroll: true });
    disegnaPannello();
  }

  function disegnaPannello() {
    $("quanti").textContent = quanti;
    $("meno").disabled = quanti <= 1;
    $("piu").disabled = quanti >= QUANTITA_MAX;

    const testo = pulisci($("nome").value);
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
      disegnaPannello();
      $("nome").focus();
    };
    const trovati = [...inizio, ...parola].slice(0, SUGGERIMENTI_MAX).map(([p, da]) => {
      const a = da + testo.length;
      const b = tasto("", "", scegli(p), el("span", "", p.slice(0, da), el("b", "", p.slice(da, a)), p.slice(a)));
      const voce = trova(p);
      if (voce) b.append(el("small", "", voce.presa ? "già preso" : `in lista ×${voce.quantita}`));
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

  // --- Aggiungere ---
  function metti() {
    const nome = pulisci($("nome").value);
    if (nome) {
      // Se c'è già da prendere, le quantità si sommano.
      const voce = trova(nome);
      const totale = quanti + (voce && !voce.presa ? voce.quantita : 0);
      $("nome").value = "";
      const quantita = Math.min(totale, QUANTITA_MAX);
      quanti = 1;
      esegui({ azione: "metti", nome, quantita });
      scrollTo({ top: 0 });
    }
    $("nome").focus();
  }
  $("pannello").onsubmit = (e) => { e.preventDefault(); metti(); };
  $("nome").oninput = disegnaPannello;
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
    const nomi = voci.filter((v) => v.presa).map((v) => v.nome);
    if (!nomi.length) return cambiaModo(false);
    const mancano = voci.length - nomi.length;
    conferma(
      (nomi.length === 1 ? "Tolgo dall'elenco la cosa presa" : `Tolgo dall'elenco le ${nomi.length} cose prese`) +
      (mancano === 0 ? "." : mancano === 1 ? ". Quella che manca resta in lista." : `. Le ${mancano} che mancano restano in lista.`),
      "Finisci",
      () => { esegui({ azione: "finisci", nomi }); cambiaModo(false); },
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
