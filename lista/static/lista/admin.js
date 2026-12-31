"use strict";
{
  const $ = (id) => document.getElementById(id);
  const elenco = $("categorie");
  let { categorie } = JSON.parse($("stato").textContent);

  const avvisa = (testo) => {
    $("avviso").textContent = testo || "";
    $("avviso").hidden = !testo;
  };

  // Una richiesta alla volta, nell'ordine in cui sono state fatte.
  let fila = Promise.resolve();
  const invia = (azione) => (fila = fila.then(async () => {
    try {
      const risposta = await fetch("/api/azione/", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": $("csrf").value },
        body: JSON.stringify(azione),
        signal: AbortSignal.timeout(12000),
      });
      if (risposta.status === 403) return location.reload();
      if (!risposta.ok) throw new Error(risposta.status);
      ({ categorie } = await risposta.json());
      avvisa();
      return true;
    } catch {
      avvisa("Non sono riuscito a salvare. Controlla la rete e riprova.");
    } finally {
      if (!inMano) disegna();
    }
  }));

  const tasto = (classe, descrizione, icona) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = classe;
    b.setAttribute("aria-label", descrizione);
    b.innerHTML = `<svg aria-hidden="true"><use href="#i-${icona}"/></svg>`;
    return b;
  };

  const riga = ([codice, titolo]) => {
    const li = document.createElement("li");
    li.dataset.codice = codice;
    const maniglia = tasto("maniglia", `Sposta ${titolo}: trascina o usa le frecce`, "maniglia");
    maniglia.onpointerdown = (e) => prendi(e, li);
    maniglia.onkeydown = (e) => {
      const vicina = { ArrowUp: li.previousElementSibling, ArrowDown: li.nextElementSibling }[e.key];
      if (!vicina) return;
      e.preventDefault();
      if (e.key === "ArrowUp") li.after(vicina);
      else li.before(vicina);
      salvaOrdine();
    };
    const nome = document.createElement("span");
    nome.className = "nome";
    nome.textContent = titolo;
    li.append(maniglia, nome);
    if (codice !== "altro") {
      const x = tasto("togli", `Elimina ${titolo}`, "x");
      x.onclick = () => {
        $("domanda").textContent = `Vuoi eliminare «${titolo}»? I suoi prodotti passano in Altro.`;
        $("si").onclick = () => {
          $("popup").close();
          invia({ azione: "elimina_categoria", codice });
        };
        $("popup").showModal();
      };
      li.append(x);
    }
    return li;
  };

  function disegna() {
    const attivo = elenco.contains(document.activeElement) && document.activeElement.closest("li").dataset.codice;
    elenco.replaceChildren(...categorie.map(riga));
    if (attivo) elenco.querySelector(`[data-codice="${CSS.escape(attivo)}"] .maniglia`)?.focus({ preventScroll: true });
  }

  const ordine = () => [...elenco.children].map((li) => li.dataset.codice);
  const salvaOrdine = () => invia({ azione: "ordina_categorie", codici: ordine() });

  // --- Trascinamento. La riga presa resta ferma nella pagina e si spostano le vicine:
  // togliendola e rimettendola, il telefono interromperebbe il tocco. ---
  let inMano = null;

  function prendi(e, li) {
    if (inMano || e.button) return;
    e.preventDefault();
    const prima = ordine().join();
    let y = e.clientY;
    inMano = li;
    li.classList.add("presa-in-mano");

    const sposta = () => {
      for (let v; (v = li.previousElementSibling) && y < meta(v); ) li.after(v);
      for (let v; (v = li.nextElementSibling) && y > meta(v); ) li.before(v);
    };
    const meta = (v) => { const r = v.getBoundingClientRect(); return r.top + r.height / 2; };
    // Vicino ai bordi dello schermo la pagina scorre da sola.
    const scorri = setInterval(() => {
      const alto = document.querySelector(".alto").offsetHeight + 40;
      const passo = y < alto ? -8 : y > innerHeight - 60 ? 8 : 0;
      if (passo) { scrollBy(0, passo); sposta(); }
    }, 16);

    const muovi = (ev) => {
      if (ev.pointerId !== e.pointerId) return;
      y = ev.clientY;
      sposta();
    };
    const lascia = (ev) => {
      if (ev.pointerId !== e.pointerId) return;
      clearInterval(scorri);
      removeEventListener("pointermove", muovi);
      removeEventListener("pointerup", lascia);
      removeEventListener("pointercancel", lascia);
      li.classList.remove("presa-in-mano");
      inMano = null;
      if (ordine().join() !== prima) salvaOrdine();
    };
    addEventListener("pointermove", muovi);
    addEventListener("pointerup", lascia);
    addEventListener("pointercancel", lascia);
  }

  $("nuova").onsubmit = async (e) => {
    e.preventDefault();
    const nome = $("nome").value.trim();
    if (nome && await invia({ azione: "nuova_categoria", nome })) $("nome").value = "";
  };
  $("no").onclick = () => $("popup").close();
  $("popup").onclick = (e) => { if (e.target === $("popup")) $("popup").close(); };

  disegna();
}
