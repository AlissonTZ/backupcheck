# Data Model: Painel de Backups

## DatabaseInstance

| Campo | Tipo | Regras |
|---|---|---|
| client_name | CharField(120) | obrigatório |
| name | CharField(120) | obrigatório |
| environment | choices: production, staging | padrão production |
| expected_interval_hours | PositiveIntegerField | > 0 (check constraint) |
| created_by | FK(User, PROTECT) | autor do cadastro |
| created_at / updated_at | DateTimeField | automáticos |

Constraint: `UniqueConstraint(Lower(client_name), Lower(name), environment)`.

## BackupRun

| Campo | Tipo | Regras |
|---|---|---|
| database | FK(DatabaseInstance, CASCADE, related_name="runs") | |
| executed_at | DateTimeField | não pode ser futuro |
| status | choices: success, failure | |
| size_mb | DecimalField(12,2), null/blank | ≥ 0 quando informado |
| notes | TextField, blank | |
| registered_by | FK(User, PROTECT) | autor do registro |
| updated_by | FK(User, PROTECT), null/blank | última correção |
| created_at / updated_at | DateTimeField | automáticos |

## Regra de situação (calculada, não salva)

1. Sem nenhuma execução → **sem registro**
2. Última execução = falha → **falha**
3. Último sucesso há mais tempo que `expected_interval_hours` → **atrasado**
4. Caso contrário → **em dia**

Exatamente no limite (último sucesso + periodicidade = agora) ainda é
"em dia"; atrasa a partir do instante seguinte.
