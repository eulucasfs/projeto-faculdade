# Relatório de testes — EquipTrack

Data da execução: 27/11/2026

| Código | Cenário | Resultado esperado | Resultado obtido |
|---|---|---|---|
| CT01 | Login com credenciais válidas | Redirecionamento para `/dashboard` | Aprovado |
| CT02 | Acesso a `/equipamentos` sem autenticação | Redirecionamento para `/login` | Aprovado |
| CT03 | Cadastro com patrimônio inédito | Equipamento criado com status Disponível | Aprovado |
| CT04 | Cadastro com patrimônio duplicado | Mensagem de erro e nenhum registro duplicado | Aprovado |
| CT05 | Empréstimo de equipamento disponível | Empréstimo criado e status alterado para Emprestado | Aprovado |
| CT06 | Devolução de empréstimo ativo | Devolução registrada e status alterado para Disponível | Aprovado |

Os seis cenários foram executados automaticamente com `python -m unittest discover -s tests -v`.

## Demonstração

1. Faça login com `admin@equiptrack.local` / `Admin@123`, ou configure os valores pelas variáveis de ambiente.
2. Consulte os indicadores reais no Dashboard.
3. Cadastre um equipamento na página Equipamentos.
4. Cadastre um solicitante na página Solicitantes.
5. Use Novo empréstimo para vincular equipamento disponível e solicitante.
6. Registre a devolução na tabela do Dashboard e informe observações opcionais.
