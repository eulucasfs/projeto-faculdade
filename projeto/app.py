import os
from datetime import datetime
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

import database


app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("EQUIPTRACK_SECRET_KEY", "equiptrack-local-development")
app.config["TEMPLATES_AUTO_RELOAD"] = True


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "operador_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.context_processor
def inject_operador():
    return {"operador_nome": session.get("operador_nome")}


@app.route("/")
def index():
    return redirect(url_for("dashboard" if "operador_id" in session else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if "operador_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip()
        senha = request.form.get("senha", "")
        with database.get_connection() as connection:
            operador = connection.execute(
                "SELECT id, nome, senha_hash FROM operadores WHERE email = ?", (email,)
            ).fetchone()

        if operador and check_password_hash(operador["senha_hash"], senha):
            session.clear()
            session["operador_id"] = operador["id"]
            session["operador_nome"] = operador["nome"]
            return redirect(url_for("dashboard"))
        flash("E-mail ou senha inválidos.", "error")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    today = datetime.now().strftime("%Y-%m-%d")
    with database.get_connection() as connection:
        total = connection.execute("SELECT COUNT(*) FROM equipamentos").fetchone()[0]
        disponiveis = connection.execute(
            "SELECT COUNT(*) FROM equipamentos WHERE status = 'Disponível'"
        ).fetchone()[0]
        emprestados = connection.execute(
            "SELECT COUNT(*) FROM equipamentos WHERE status = 'Emprestado'"
        ).fetchone()[0]
        atrasados = connection.execute(
            "SELECT COUNT(*) FROM emprestimos WHERE data_devolucao IS NULL AND date(data_prevista) < date(?)",
            (today,),
        ).fetchone()[0]
        emprestimos = connection.execute(
            """
            SELECT e.id, eq.patrimonio, eq.nome AS equipamento,
                   s.nome AS solicitante, e.data_prevista
            FROM emprestimos e
            JOIN equipamentos eq ON eq.id = e.equipamento_id
            JOIN solicitantes s ON s.id = e.solicitante_id
            WHERE e.data_devolucao IS NULL
            ORDER BY e.data_prevista ASC
            """
        ).fetchall()
    return render_template(
        "dashboard.html",
        total=total,
        disponiveis=disponiveis,
        emprestados=emprestados,
        atrasados=atrasados,
        emprestimos=emprestimos,
        hoje=today,
    )


@app.route("/equipamentos", methods=["GET", "POST"])
@login_required
def equipamentos():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        categoria = request.form.get("categoria", "").strip()
        patrimonio = request.form.get("patrimonio", "").strip()
        if not nome or not categoria or not patrimonio:
            flash("Preencha todos os campos do equipamento.", "error")
        else:
            try:
                with database.get_connection() as connection:
                    connection.execute(
                        "INSERT INTO equipamentos (nome, categoria, patrimonio, status) VALUES (?, ?, ?, 'Disponível')",
                        (nome, categoria, patrimonio),
                    )
                flash("Equipamento cadastrado com sucesso.", "success")
                return redirect(url_for("equipamentos"))
            except database.sqlite3.IntegrityError:
                flash("Já existe um equipamento com este patrimônio.", "error")

    pesquisa = request.args.get("q", "").strip()
    filtro_status = request.args.get("status", "").strip()
    query = "SELECT id, nome, categoria, patrimonio, status FROM equipamentos WHERE 1=1"
    parametros = []
    if pesquisa:
        query += " AND (nome LIKE ? OR patrimonio LIKE ?)"
        parametros.extend([f"%{pesquisa}%", f"%{pesquisa}%"])
    if filtro_status:
        query += " AND status = ?"
        parametros.append(filtro_status)
    query += " ORDER BY nome"
    with database.get_connection() as connection:
        equipamentos_lista = connection.execute(query, parametros).fetchall()
    return render_template(
        "equipamentos.html",
        equipamentos=equipamentos_lista,
        pesquisa=pesquisa,
        filtro_status=filtro_status,
    )


@app.route("/emprestimos/novo", methods=["GET", "POST"])
@login_required
def novo_emprestimo():
    with database.get_connection() as connection:
        disponiveis = connection.execute(
            "SELECT id, nome, patrimonio FROM equipamentos WHERE status = 'Disponível' ORDER BY nome"
        ).fetchall()
        solicitantes = connection.execute(
            "SELECT id, nome, matricula FROM solicitantes ORDER BY nome"
        ).fetchall()

    if request.method == "POST":
        equipamento_id = request.form.get("equipamento_id")
        solicitante_id = request.form.get("solicitante_id")
        data_prevista = request.form.get("data_prevista", "").strip()
        if not equipamento_id or not solicitante_id or not data_prevista:
            flash("Selecione equipamento, solicitante e data prevista.", "error")
        else:
            try:
                datetime.strptime(data_prevista, "%Y-%m-%d")
                with database.get_connection() as connection:
                    connection.execute("BEGIN")
                    equipamento = connection.execute(
                        "SELECT status FROM equipamentos WHERE id = ?", (equipamento_id,)
                    ).fetchone()
                    if not equipamento or equipamento["status"] != "Disponível":
                        raise ValueError("O equipamento não está disponível.")
                    data_retirada = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    connection.execute(
                        """
                        INSERT INTO emprestimos
                        (equipamento_id, solicitante_id, operador_id, data_retirada, data_prevista)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            equipamento_id,
                            solicitante_id,
                            session["operador_id"],
                            data_retirada,
                            data_prevista,
                        ),
                    )
                    connection.execute(
                        "UPDATE equipamentos SET status = 'Emprestado' WHERE id = ?",
                        (equipamento_id,),
                    )
                    connection.commit()
                flash("Empréstimo registrado com sucesso.", "success")
                return redirect(url_for("dashboard"))
            except ValueError as error:
                flash(str(error), "error")
            except database.sqlite3.Error:
                flash("Não foi possível registrar o empréstimo.", "error")

    return render_template(
        "novo_emprestimo.html",
        disponiveis=disponiveis,
        solicitantes=solicitantes,
        minimo=datetime.now().strftime("%Y-%m-%d"),
    )


@app.route("/emprestimos/<int:emprestimo_id>/devolver", methods=["POST"])
@login_required
def devolver(emprestimo_id):
    observacao = request.form.get("observacao", "").strip() or None
    data_devolucao = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with database.get_connection() as connection:
            connection.execute("BEGIN")
            emprestimo = connection.execute(
                "SELECT equipamento_id FROM emprestimos WHERE id = ? AND data_devolucao IS NULL",
                (emprestimo_id,),
            ).fetchone()
            if not emprestimo:
                raise ValueError("Empréstimo não encontrado ou já encerrado.")
            connection.execute(
                "UPDATE emprestimos SET data_devolucao = ?, observacao = ? WHERE id = ?",
                (data_devolucao, observacao, emprestimo_id),
            )
            connection.execute(
                "UPDATE equipamentos SET status = 'Disponível' WHERE id = ?",
                (emprestimo["equipamento_id"],),
            )
            connection.commit()
        flash("Devolução registrada com sucesso.", "success")
    except ValueError as error:
        flash(str(error), "error")
    except database.sqlite3.Error:
        flash("Não foi possível registrar a devolução.", "error")
    return redirect(url_for("dashboard"))


@app.route("/solicitantes", methods=["GET", "POST"])
@login_required
def solicitantes():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        matricula = request.form.get("matricula", "").strip()
        departamento = request.form.get("departamento", "").strip()
        email = request.form.get("email", "").strip()
        if not nome or not matricula or not departamento or not email:
            flash("Preencha todos os campos do solicitante.", "error")
        else:
            try:
                with database.get_connection() as connection:
                    connection.execute(
                        "INSERT INTO solicitantes (nome, matricula, departamento, email) VALUES (?, ?, ?, ?)",
                        (nome, matricula, departamento, email),
                    )
                flash("Solicitante cadastrado com sucesso.", "success")
                return redirect(url_for("solicitantes"))
            except database.sqlite3.IntegrityError:
                flash("Já existe um solicitante com esta matrícula.", "error")

    pesquisa = request.args.get("q", "").strip()
    query = "SELECT id, nome, matricula, departamento, email FROM solicitantes"
    parametros = []
    if pesquisa:
        query += " WHERE nome LIKE ? OR matricula LIKE ? OR departamento LIKE ?"
        parametros = [f"%{pesquisa}%"] * 3
    query += " ORDER BY nome"
    with database.get_connection() as connection:
        solicitantes_lista = connection.execute(query, parametros).fetchall()
    return render_template("solicitantes.html", solicitantes=solicitantes_lista, pesquisa=pesquisa)


if __name__ == "__main__":
    database.init_db()
    app.run(host="127.0.0.1", port=5000, debug=True)
