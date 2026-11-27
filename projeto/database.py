import os
import sqlite3

from werkzeug.security import generate_password_hash


DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "equiptrack.db")


def get_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS operadores (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                senha_hash TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS equipamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                categoria TEXT NOT NULL,
                patrimonio TEXT NOT NULL UNIQUE,
                status TEXT NOT NULL CHECK(status IN ('Disponível', 'Emprestado', 'Manutenção'))
            );

            CREATE TABLE IF NOT EXISTS solicitantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome TEXT NOT NULL,
                matricula TEXT NOT NULL UNIQUE,
                departamento TEXT NOT NULL,
                email TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS emprestimos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                equipamento_id INTEGER NOT NULL,
                solicitante_id INTEGER NOT NULL,
                operador_id INTEGER NOT NULL,
                data_retirada TEXT NOT NULL,
                data_prevista TEXT NOT NULL,
                data_devolucao TEXT,
                observacao TEXT,
                FOREIGN KEY (equipamento_id) REFERENCES equipamentos(id),
                FOREIGN KEY (solicitante_id) REFERENCES solicitantes(id),
                FOREIGN KEY (operador_id) REFERENCES operadores(id)
            );
            """
        )

        admin_email = os.getenv("EQUIPTRACK_ADMIN_EMAIL", "admin@equiptrack.local")
        admin_password = os.getenv("EQUIPTRACK_ADMIN_PASSWORD", "Admin@123")
        admin = connection.execute(
            "SELECT id FROM operadores WHERE email = ?", (admin_email,)
        ).fetchone()
        if not admin:
            connection.execute(
                "INSERT INTO operadores (nome, email, senha_hash) VALUES (?, ?, ?)",
                ("Administrador", admin_email, generate_password_hash(admin_password)),
            )

        if connection.execute("SELECT COUNT(*) FROM equipamentos").fetchone()[0] == 0:
            connection.executemany(
                "INSERT INTO equipamentos (nome, categoria, patrimonio, status) VALUES (?, ?, ?, ?)",
                [
                    ("Notebook Dell Latitude", "Informática", "PAT-0001", "Disponível"),
                    ("Projetor Epson", "Audiovisual", "PAT-0002", "Disponível"),
                    ("Multímetro Digital", "Eletrônica", "PAT-0003", "Disponível"),
                ],
            )

        if connection.execute("SELECT COUNT(*) FROM solicitantes").fetchone()[0] == 0:
            connection.executemany(
                "INSERT INTO solicitantes (nome, matricula, departamento, email) VALUES (?, ?, ?, ?)",
                [
                    ("Maria Silva", "2026001", "Laboratório", "maria@equiptrack.local"),
                    ("João Santos", "2026002", "Suporte Técnico", "joao@equiptrack.local"),
                ],
            )
