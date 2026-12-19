# Implementation Plan: Registro Automático via API

**Spec**: [spec.md](spec.md)

## Conceitos envolvidos (para estudo)

- **API HTTP/JSON**: em vez de uma pessoa clicando num formulário, um
  programa (o script) faz um `POST` com JSON. A view não devolve HTML,
  devolve `JsonResponse` com código de status (201 criado, 200 reenvio,
  400 dados inválidos, 401 sem autenticação, 409 conflito).
- **Autenticação por token Bearer**: quem chama prova quem é com um
  segredo no cabeçalho `Authorization: Bearer <token>`. Não há sessão
  nem cookie — por isso a view é `csrf_exempt`: CSRF protege formulários
  de navegador logado, e aqui não existe navegador nem login.
- **Hash de token**: guardamos só o SHA-256 do token, nunca o token.
  Se o banco vazar, ninguém consegue usar os hashes para chamar a API.
  SHA-256 rápido basta porque o token é aleatório e longo (diferente de
  senha humana, que pede algoritmo lento como o PBKDF2 do Django).
- **Idempotência**: repetir a mesma requisição tem o mesmo efeito de
  fazê-la uma vez. A chave (`Idempotency-Key`) + constraint única no
  banco garantem isso mesmo com reenvios simultâneos.
- **Origem do registro**: campo `origin` separa lançamento manual de
  automático, para auditoria e para o histórico fazer sentido.

## Decisões

- **Sem Django REST Framework**: um único endpoint não justifica a
  dependência (constitution, princípio 6). View comum + `json` da
  biblioteca padrão. DRF entra quando houver vários endpoints.
- **Token no próprio `DatabaseInstance`**: campos `api_token_hash`,
  `api_token_created_at`, `api_token_last_used_at`. Um token ativo por
  banco; gerar de novo substitui (rotação), revogar limpa o hash.
- **`registered_by` vira opcional**: execução automática não tem usuário.
  O histórico mostra "API (automático)" nesse caso.
- **Token exibido uma vez**: guardado na sessão só até a próxima tela
  (padrão *post/redirect/get* + leitura única), nunca no banco.

## Mudanças

| Arquivo | Mudança |
|---|---|
| `backups/models.py` | token (hash), `origin`, `idempotency_key`, fingerprint |
| `backups/api.py` | endpoint `POST /api/runs/` |
| `backups/views.py` | gerar/revogar token (só admin) |
| `backups/urls.py` | rotas da API e do token |
| `templates/backups/database_detail.html` | origem no histórico + cartão do token |
| `examples/backup_e_avisa.sh` | `pg_dump` + aviso com curl |
| `backups/tests/test_api.py` | testes da API, token e idempotência |
