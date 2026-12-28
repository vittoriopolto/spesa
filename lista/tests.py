import json

from django.test import TestCase

from .models import Prodotto, Voce


class ListaTest(TestCase):
    def azione(self, azione, atteso=200, **dati):
        risposta = self.client.post(
            "/api/azione/", json.dumps({"azione": azione, **dati}), content_type="application/json"
        )
        self.assertEqual(risposta.status_code, atteso)
        return risposta.json()

    def test_un_prodotto_nuovo_entra_in_elenco_e_nei_suggerimenti(self):
        stato = self.azione("metti", nome="  salsa   tahina ", quantita=2)
        self.assertEqual(stato["voci"], [{"nome": "Salsa tahina", "quantita": 2, "presa": False}])
        self.assertIn("Salsa tahina", stato["prodotti"])

    def test_un_prodotto_gia_noto_non_si_duplica(self):
        prima = Prodotto.objects.count()
        stato = self.azione("metti", nome="LATTE", quantita=1)
        self.assertEqual(stato["voci"][0]["nome"], "Latte")
        self.assertEqual(Prodotto.objects.count(), prima)

    def test_la_stessa_azione_rimandata_non_conta_due_volte(self):
        self.azione("metti", nome="Uova", quantita=3)
        stato = self.azione("metti", nome="Uova", quantita=3)
        self.assertEqual(stato["voci"], [{"nome": "Uova", "quantita": 3, "presa": False}])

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
        self.assertEqual(stato["voci"], [{"nome": "Uova", "quantita": 2, "presa": False}])

    def test_cancella_lascia_il_prodotto_nei_suggerimenti(self):
        self.azione("metti", nome="Salsa tahina", quantita=1)
        stato = self.azione("cancella", nome="Salsa tahina")
        self.assertEqual(stato["voci"], [])
        self.assertIn("Salsa tahina", stato["prodotti"])

    def test_finisci_toglie_solo_le_cose_prese(self):
        for nome in ("Latte", "Uova", "Pane"):
            self.azione("metti", nome=nome, quantita=1)
        self.azione("segna", nome="Latte", presa=True)
        stato = self.azione("finisci", nomi=["Latte", "Uova"])
        self.assertEqual({v["nome"] for v in stato["voci"]}, {"Uova", "Pane"})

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
            {"azione": "finisci", "nomi": [1]},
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
