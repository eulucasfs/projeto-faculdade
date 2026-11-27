import os
import unittest
import gc

import app as app_module
import database


class EquipTrackTestCase(unittest.TestCase):
    def setUp(self):
        self.original_database = database.DATABASE
        database.DATABASE = os.path.join(os.path.dirname(__file__), "test_equiptrack.db")
        if os.path.exists(database.DATABASE):
            os.remove(database.DATABASE)
        database.init_db()
        app_module.app.config.update(TESTING=True, SECRET_KEY="test-key")
        self.client = app_module.app.test_client()

    def tearDown(self):
        database.DATABASE = self.original_database
        gc.collect()
        test_database = os.path.join(os.path.dirname(__file__), "test_equiptrack.db")
        if os.path.exists(test_database):
            os.remove(test_database)

    def login(self):
        return self.client.post(
            "/login",
            data={"email": "admin@equiptrack.local", "senha": "Admin@123"},
            follow_redirects=False,
        )

    def test_ct01_login_valido(self):
        response = self.login()
        self.assertEqual(response.status_code, 302)
        self.assertIn("/dashboard", response.location)

    def test_ct02_sem_autenticacao(self):
        response = self.client.get("/equipamentos", follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.location)

    def test_ct03_cadastro_patrimonio_novo(self):
        self.login()
        response = self.client.post(
            "/equipamentos",
            data={"nome": "Kit Arduino", "categoria": "Eletrônica", "patrimonio": "PAT-TEST-01"},
            follow_redirects=True,
        )
        self.assertIn(b"Equipamento cadastrado com sucesso", response.data)

    def test_ct04_patrimonio_duplicado(self):
        self.login()
        self.client.post(
            "/equipamentos",
            data={"nome": "Notebook teste", "categoria": "Informática", "patrimonio": "PAT-DUP"},
        )
        response = self.client.post(
            "/equipamentos",
            data={"nome": "Outro notebook", "categoria": "Informática", "patrimonio": "PAT-DUP"},
        )
        self.assertIn("patrimônio".encode("utf-8"), response.data)

    def test_ct05_emprestimo_disponivel(self):
        self.login()
        with database.get_connection() as connection:
            equipamento = connection.execute(
                "SELECT id FROM equipamentos WHERE status = 'Disponível' LIMIT 1"
            ).fetchone()
            solicitante = connection.execute("SELECT id FROM solicitantes LIMIT 1").fetchone()
        response = self.client.post(
            "/emprestimos/novo",
            data={
                "equipamento_id": equipamento["id"],
                "solicitante_id": solicitante["id"],
                "data_prevista": "2027-12-31",
            },
            follow_redirects=True,
        )
        self.assertIn("Empréstimo registrado com sucesso".encode("utf-8"), response.data)
        with database.get_connection() as connection:
            status = connection.execute(
                "SELECT status FROM equipamentos WHERE id = ?", (equipamento["id"],)
            ).fetchone()[0]
        self.assertEqual(status, "Emprestado")

    def test_ct06_devolucao(self):
        self.login()
        with database.get_connection() as connection:
            equipamento = connection.execute(
                "SELECT id FROM equipamentos WHERE status = 'Disponível' LIMIT 1"
            ).fetchone()
            solicitante = connection.execute("SELECT id FROM solicitantes LIMIT 1").fetchone()
        self.client.post(
            "/emprestimos/novo",
            data={
                "equipamento_id": equipamento["id"],
                "solicitante_id": solicitante["id"],
                "data_prevista": "2027-12-31",
            },
        )
        with database.get_connection() as connection:
            emprestimo = connection.execute(
                "SELECT id FROM emprestimos WHERE data_devolucao IS NULL LIMIT 1"
            ).fetchone()
        response = self.client.post(
            f"/emprestimos/{emprestimo['id']}/devolver",
            data={"observacao": "Equipamento em bom estado"},
            follow_redirects=True,
        )
        self.assertIn("Devolução registrada com sucesso".encode("utf-8"), response.data)
        with database.get_connection() as connection:
            status = connection.execute(
                "SELECT status FROM equipamentos WHERE id = ?", (equipamento["id"],)
            ).fetchone()[0]
        self.assertEqual(status, "Disponível")


if __name__ == "__main__":
    unittest.main(verbosity=2)
