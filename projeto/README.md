# EquipTrack

Sistema Flask/SQLite de controle de empréstimo e rastreabilidade de equipamentos.

## Executar no VS Code

1. Instale o Python 3.12.
2. Abra esta pasta no VS Code.
3. Crie o ambiente virtual e instale as dependências:

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python app.py
```

4. Acesse `http://127.0.0.1:5000`.

As credenciais iniciais são configuráveis pelas variáveis de ambiente:

- `EQUIPTRACK_ADMIN_EMAIL` — padrão `admin@equiptrack.local`
- `EQUIPTRACK_ADMIN_PASSWORD` — padrão `Admin@123`
- `EQUIPTRACK_SECRET_KEY` — chave da sessão

Antes do primeiro acesso, a inicialização cria o banco `equiptrack.db`, o operador administrador e dados fictícios de exemplo.

## Testes

```bat
python -m unittest discover -s tests -v
```
