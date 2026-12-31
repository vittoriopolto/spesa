import json
from importlib import import_module

from django.test import TestCase

from .models import Categoria, Prodotto, Voce


class ListaTest(TestCase):
    def azione(self, azione, atteso=200, **dati):
        risposta = self.client.post(
            "/api/azione/", json.dumps({"azione": azione, **dati}), content_type="application/json"
        )
        self.assertEqual(risposta.status_code, atteso)
        return risposta.json()

    def test_un_prodotto_nuovo_entra_in_elenco_e_nei_suggerimenti(self):
        stato = self.azione("metti", nome="  salsa   tahina ", quantita=2)
        self.assertEqual(stato["voci"], [{"nome": "Salsa tahina", "nota": "", "quantita": 2, "presa": False}])
        self.assertIn("Salsa tahina", stato["prodotti"])

    def test_un_prodotto_gia_noto_non_si_duplica(self):
        prima = Prodotto.objects.count()
        stato = self.azione("metti", nome="LATTE", quantita=1)
        self.assertEqual(stato["voci"][0]["nome"], "Latte")
        self.assertEqual(Prodotto.objects.count(), prima)

    def test_la_stessa_azione_rimandata_non_conta_due_volte(self):
        self.azione("metti", nome="Uova", quantita=3)
        stato = self.azione("metti", nome="Uova", quantita=3)
        self.assertEqual(stato["voci"], [{"nome": "Uova", "nota": "", "quantita": 3, "presa": False}])

    def test_cambia_quantita(self):
        self.azione("metti", nome="Uova", quantita=1)
        self.assertEqual(self.azione("quantita", nome="Uova", quantita=6)["voci"][0]["quantita"], 6)

    def test_presa_e_rimessa_in_lista(self):
        self.azione("metti", nome="Uova", quantita=1)
        self.assertTrue(self.azione("segna", nome="Uova", presa=True)["voci"][0]["presa"])
        self.assertFalse(self.azione("segna", nome="Uova", presa=False)["voci"][0]["presa"])

    def test_aggiungere_una_cosa_presa_la_rimette_in_lista(self):
        self.azione("metti", nome="Uova", quantita=1)
        self.azione("segna", nome="Uova", presa=True)
        stato = self.azione("metti", nome="Uova", quantita=2)
        self.assertEqual(stato["voci"], [{"nome": "Uova", "nota": "", "quantita": 2, "presa": False}])

    def test_cancella_lascia_il_prodotto_nei_suggerimenti(self):
        self.azione("metti", nome="Salsa tahina", quantita=1)
        stato = self.azione("cancella", nome="Salsa tahina")
        self.assertEqual(stato["voci"], [])
        self.assertIn("Salsa tahina", stato["prodotti"])

    def test_finisci_toglie_solo_le_cose_prese(self):
        for nome in ("Latte", "Uova", "Pane"):
            self.azione("metti", nome=nome, quantita=1)
        self.azione("segna", nome="Latte", presa=True)
        stato = self.azione("finisci", voci=[{"nome": "Latte"}, {"nome": "Uova"}])
        self.assertEqual({v["nome"] for v in stato["voci"]}, {"Uova", "Pane"})

    def test_lo_stesso_prodotto_due_volte_con_note_diverse(self):
        self.azione("metti", nome="Colluttorio", quantita=1)
        self.azione("metti", nome="Colluttorio", nota=" senza  alcol ", quantita=1)
        stato = self.azione("metti", nome="colluttorio", nota="Senza alcol", quantita=2)
        self.assertEqual(
            [(v["nome"], v["nota"], v["quantita"]) for v in stato["voci"]],
            [("Colluttorio", "senza alcol", 2), ("Colluttorio", "", 1)],
        )
        self.assertEqual(stato["prodotti"].count("Colluttorio"), 1)

    def test_le_azioni_toccano_solo_la_riga_con_quella_nota(self):
        self.azione("metti", nome="Colluttorio", quantita=1)
        self.azione("metti", nome="Colluttorio", nota="alla menta", quantita=1)
        stato = self.azione("segna", nome="Colluttorio", nota="alla menta", presa=True)
        self.assertEqual([(v["nota"], v["presa"]) for v in stato["voci"]],
                         [("alla menta", True), ("", False)])
        voci = [{"nome": "Colluttorio", "nota": "alla menta"}]
        stato = self.azione("finisci", voci=voci)
        self.assertEqual([v["nota"] for v in stato["voci"]], [""])

    def test_la_nota_non_resta_da_nessuna_parte(self):
        self.azione("metti", nome="Colluttorio", nota="alla menta", quantita=1)
        stato = self.azione("cancella", nome="Colluttorio", nota="alla menta")
        self.assertNotIn("menta", json.dumps(stato))
        self.assertFalse(Voce.objects.exists())

    def test_una_pagina_aperta_da_prima_delle_note_finisce_la_spesa(self):
        self.azione("metti", nome="Latte", quantita=1)
        self.azione("segna", nome="Latte", presa=True)
        self.assertEqual(self.azione("finisci", nomi=["Latte"])["voci"], [])

    def test_la_categoria_scelta_resta_al_prodotto(self):
        self.azione("metti", nome="Crocchette", quantita=1, categoria="mici")
        self.azione("cancella", nome="Crocchette")
        stato = self.azione("metti", nome="crocchette", quantita=1)
        self.assertEqual(stato["categoria_di"]["Crocchette"], "mici")

    def test_senza_categoria_va_in_altro(self):
        stato = self.azione("metti", nome="Salsa tahina", quantita=1)
        self.assertEqual(stato["categoria_di"]["Salsa tahina"], "altro")

    def test_cambia_categoria(self):
        self.azione("metti", nome="Salsa tahina", quantita=1)
        stato = self.azione("categoria", nome="salsa tahina", categoria="scatolame")
        self.assertEqual(stato["categoria_di"]["Salsa tahina"], "scatolame")

    def test_i_prodotti_iniziali_hanno_una_categoria(self):
        assegna = import_module("lista.migrations.0004_categorie").CATEGORIE
        self.assertLessEqual(set(assegna), set(Categoria.values))
        di = self.client.get("/api/stato/").json()["categoria_di"]
        self.assertEqual((di["Mele"], di["Latte"], di["Tonno"]), ("frutta-verdura", "frigo", "scatolame"))

    def test_la_migrazione_riconosce_anche_i_nomi_piu_lunghi(self):
        trova = import_module("lista.migrations.0004_categorie").trova
        self.assertEqual(trova("latte senza lattosio"), "frigo")
        self.assertEqual(trova("pizza surgelata margherita"), "surgelati")
        self.assertEqual(trova("melassa"), None)

    def test_richieste_sbagliate(self):
        for dati in (
            {"azione": "metti", "nome": "  ", "quantita": 1},
            {"azione": "metti", "nome": "x" * 81, "quantita": 1},
            {"azione": "metti", "nome": "a\0b", "quantita": 1},
            {"azione": "metti", "nome": "Latte", "quantita": 0},
            {"azione": "metti", "nome": "Latte", "quantita": True},
            {"azione": "metti", "nome": 5, "quantita": 1},
            {"azione": "segna", "nome": "Latte", "presa": "si"},
            {"azione": "segna", "presa": True},
            {"azione": "metti", "nome": "Latte", "nota": "x" * 121, "quantita": 1},
            {"azione": "metti", "nome": "Latte", "nota": None, "quantita": 1},
            {"azione": "finisci", "nomi": [1]},
            {"azione": "finisci", "voci": ["Latte"]},
            {"azione": "metti", "nome": "Latte", "quantita": 1, "categoria": "boh"},
            {"azione": "categoria", "nome": "Latte", "categoria": None},
            {"azione": "categoria", "categoria": "frigo"},
            {"azione": "boh"},
        ):
            with self.subTest(dati):
                self.azione(dati.pop("azione"), atteso=400, **dati)
        self.assertEqual(Voce.objects.count(), 0)

    def test_il_nome_non_puo_iniettare_html(self):
        self.azione("metti", nome="</script><b>", quantita=1)
        self.assertNotContains(self.client.get("/"), "</script><b>")

    def test_si_apre_senza_password(self):
        self.assertContains(self.client.get("/"), "Elenco spesa")
