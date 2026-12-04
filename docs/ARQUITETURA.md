# LegalOne: Arquitetura consolidada V1 (revisão 4)

Documento de referência do projeto. Toda alteração de decisão aprovada exige justificativa e autorização do responsável pelo produto (ByteSolutions).

**Legenda de status:** ✅ aprovado · ⚠️ proposto, aguardando aprovação (ver seção 14).

---

## 1. Escopo da V1

SaaS web responsivo, multi-tenant, para advogados autônomos e escritórios, por assinatura mensal.

**Fora da V1 (não implementar sem aprovação):** gateway de pagamento, integração com tribunais, cálculo automático de prazos, disparo automático de cobranças, Celery/notificações em segundo plano (Fase 5.5), PDF, relatórios ampliados, recursos exclusivos do plano Professional, tela de permissões personalizadas, múltiplas organizações por usuário.

## 2. Registro de decisões aprovadas

| # | Decisão |
|---|---|
| D1 | Monólito modular; FastAPI, SQLAlchemy 2, Alembic, PostgreSQL, Redis; React, TypeScript, Vite, Tailwind, TanStack Query, React Hook Form, Zod |
| D2 | Um usuário em uma única organização na V1; estrutura `users` + `memberships` pronta para várias |
| D3 | Papéis fixos (Administrador, Advogado, Colaborador, Financeiro) com permissões por seed; arquitetura pronta para personalização, sem interface |
| D4 | Celery adiado até notificações/lembretes/vencimentos; Redis permanece (rate limiting) |
| D5 | Teste de 14 dias; depois, somente leitura; limites e recursos controlados no backend (PlanGuard) |
| D6 | Armazenamento por organização: Solo 2 GB, Escritório 10 GB, Professional 50 GB, validado no upload |
| D7 | Exportação CSV na V1 (UTF-8 com BOM, `;`, decimal com vírgula), com proteção contra CSV Injection |
| D8 | Registro OAB (número + UF) vinculado à pessoa (`users`), com suporte futuro a várias inscrições |
| D9 | Ambiente: Fedora Linux + Docker + Docker Compose (não Podman) |
| D10 | "Enviar para cobrança" é manual; parcela vencida continua vencida no financeiro independentemente do card |
| D11 | Pagamento integral move o card para "Recebido" automaticamente (auditado); pagamento parcial atualiza valor pago e saldo e mantém a cobrança aberta |
| D12 | Estados da assinatura: `trialing`, `active`, `past_due`, `canceled`, `expired` (administrados manualmente) |
| D13 | Rotas técnicas liberadas em somente leitura: refresh, recuperação de senha, aceitar convite válido, trocar a própria senha |
| D14 | `subscription_requests` (`pending`, `approved`, `rejected`, `canceled`); ativação manual por administrador da ByteSolutions |
| D15 | `organizations.status` (`active`, `suspended`) com motivo, responsável e data/hora; acesso administrativo preservado para análise |
| D16 | Estorno/cancelamento de lançamento: só Administrador e Financeiro, motivo obrigatório, auditado, sem apagar o original; reabre parcela e cobrança se desfizer a quitação |
| D17 | Movimentação manual para "Recebido" bloqueada |
| D18 | Dashboard: Solo básico; Escritório e Professional com os mesmos widgets (diferença só nos limites) |
| D19 | Uma funcionalidade só é "concluída" depois que implementação e testes executaram com sucesso |

## 3. Arquitetura e stack

```
Navegador (React SPA) ── HTTPS ── Nginx (SPA + proxy /api)
                                      │
                                   FastAPI
                      ┌───────────────┼────────────────┐
                 PostgreSQL         Redis       Armazenamento S3 privado
              (dados, RLS, audit)  (rate limit)   (ver pendência P4)
```

- **Sessão:** access token curto com claims `sub`, `org`, `mid`; refresh token rotativo (detecção de reuso), vinculado à membership, guardado no PostgreSQL, entregue em cookie `HttpOnly; Secure; SameSite=Strict`.
- **Multi-organização futura:** a regra "1 organização por usuário" é um índice único parcial (`UNIQUE (user_id) WHERE status='active'`). Removê-lo e adicionar `POST /auth/switch-organization` basta; a autenticação não muda.
- **Senhas:** Argon2id. **IDs:** UUID. **Dinheiro:** `NUMERIC(14,2)` / `Decimal`, nunca `float`.
- **Administração da plataforma (ByteSolutions):** escopo próprio (`scope=platform`, sem claim `org`), rotas em `/api/platform/*`, papel de banco dedicado com políticas RLS **apenas** sobre metadados (organizações, assinaturas, solicitações, planos, histórico de suspensão). **Administradores da plataforma não leem dados de negócio dos escritórios** (clientes, processos, documentos, financeiro): sigilo profissional.

## 4. Multi-tenancy e segurança

Defesa em três camadas, todas obrigatórias:

1. **Contexto:** `organization_id` vem só do token/membership, nunca de parâmetro, corpo ou URL.
2. **Repositório com escopo:** `TenantRepository` aplica o filtro de tenant em toda leitura e preenche em toda escrita. Recurso de outro tenant devolve **404**.
3. **RLS no PostgreSQL:** `SET LOCAL app.current_org` por transação; a aplicação usa um role sem `BYPASSRLS`; migrations usam outro role (Etapa 2.2).

Reforços: FKs compostas `(organization_id, id)`; responsáveis apontam para `memberships(organization_id, user_id)`; `CPF/CNPJ` cifrado com hash para busca; rate limiting; logs sem dados pessoais; documentos em bucket privado com URL pré-assinada curta; tabelas de auditoria e lançamentos financeiros **imutáveis** (trigger bloqueia UPDATE/DELETE).

## 5. Ordem de avaliação de acesso (backend)

Cada requisição é avaliada nesta ordem; a primeira falha encerra:

1. Autenticação (token válido).
2. Contexto de tenant.
3. **Status da organização** (`suspended` → modo `suspended`).
4. **Assinatura** → modo `full` ou `read_only`.
5. **Recurso do plano** (feature flag) → `403 PLAN_FEATURE_UNAVAILABLE`.
6. **Limite do plano** (usuários, armazenamento) → `403`/`413` com código específico.
7. **Permissão do papel** (RBAC `recurso:ação`).
8. **Escopo do recurso** (repositório + RLS).

O modo de acesso é calculado **a cada requisição**, sem cache e sem job agendado.

## 6. Modos de acesso e PlanGuard

### 6.1 Resolução do modo

| Condição | Modo |
|---|---|
| `organizations.status = suspended` | `suspended` (prevalece sobre qualquer assinatura) |
| `trialing` e agora ≤ `trial_ends_at` | `full` |
| `trialing` e agora > `trial_ends_at` | `read_only` (efetivo, calculado) |
| `active` | `full` |
| `past_due` | `full` + aviso de inadimplência |
| `canceled` e agora ≤ `current_period_end` | `full` + aviso |
| `canceled` e agora > `current_period_end` | `read_only` |
| `expired` | `read_only` |

`canceled` exige `current_period_end` (constraint). O frontend usa `mode` e `warnings` apenas para exibir avisos; **a imposição é do backend**.

### 6.2 Imposição (negação por padrão)

- Todo método não seguro (POST/PUT/PATCH/DELETE) é bloqueado fora do modo `full`, a menos que a rota tenha a marca explícita `allow_read_only`. Erro: `403 SUBSCRIPTION_READ_ONLY` (ou `ORGANIZATION_SUSPENDED`).
- Rotas GET não gravam dados de negócio (auditoria e `last_login_at` são escritas do sistema).
- A verificação também existe na camada de serviço, para que workers futuros não a contornem.
- Teste automático percorre **todas** as rotas e falha se uma rota de escrita não estiver guardada nem marcada.

### 6.3 O que cada modo permite

| Operação | `full` | `read_only` | `suspended` |
|---|---|---|---|
| Login, logout | ✅ | ✅ | ✅ |
| Refresh de token | ✅ | ✅ | ✅ |
| Recuperação de senha; trocar a própria senha | ✅ | ✅ | ✅ |
| Aceitar convite válido¹ | ✅ | ✅ | ❌ |
| Consultar registros e históricos | ✅ | ✅ | ❌ |
| Ver/baixar documentos autorizados | ✅ | ✅ | ❌ |
| Exportar CSV (se o plano tiver) | ✅ | ✅ | ❌ |
| Ver assinatura e planos | ✅ | ✅ | ❌ |
| Solicitar/cancelar solicitação de contratação | ✅ | ✅ | ❌ |
| Ver aviso de suspensão (motivo e contato) | n/a | n/a | ✅ |
| Criar, editar, excluir; upload; tarefas; Kanban; financeiro; cobranças | ✅ | ❌ | ❌ |

¹ Respeita a organização do convite, a validade, o limite de usuários do plano e o papel convidado.

## 7. Modelo de dados

Toda tabela de negócio tem `id`, `organization_id` (NOT NULL, indexado), `created_at`, `updated_at`, `created_by`.

**Plataforma**
- `organizations`: nome, documento, slug, `status` (`active|suspended`), timezone (padrão `America/Sao_Paulo`), `storage_used_bytes`.
- `organization_suspensions` (histórico): `organization_id`, `reason` (obrigatório), `suspended_by`, `suspended_at`, `lifted_by`, `lifted_at`, `lift_reason`.
- `users`: email único, nome, `password_hash`, `is_active`, `is_platform_admin`, `last_login_at`.
- `memberships`: `organization_id`, `user_id`, `role_id`, `status`; único `(organization_id, user_id)`; único parcial `(user_id) WHERE status='active'` (V1).
- `permissions`, `roles` (`organization_id` nulo = papel de sistema), `role_permissions`.
- `professional_registrations`: `user_id`, `type` (`OAB`), `number`, `state` (UF), `is_primary`, `status`; único `(user_id, type, number, state)`; uma principal por pessoa.
- `invitations`, `refresh_tokens` (`membership_id`, `family_id`), `password_resets`.
- `plans`: código, nome, preço, `trial_days`=14, `limits` (`max_users`, `storage_bytes`), `features`.
- `subscriptions`: `organization_id`, `plan_id`, `status`, `started_at`, `trial_ends_at`, `current_period_end`, `canceled_at`, `activated_by`.
- `subscription_requests`: `organization_id`, `plan_id` (desejado), `requested_by`, `requested_at`, `status` (`pending|approved|rejected|canceled`), `admin_notes`, ⚠️ `resolved_by`, `resolved_at` (necessários para auditoria).
- `audit_logs`: `organization_id`, `actor_type` (`user|platform|system`), `actor_id`, `action`, `entity`, `entity_id`, `cause`, `diff` (sem dados sensíveis), `ip`, `created_at`. Imutável.

**CRM e operação:** `clients`, `interactions`, `legal_cases`, `case_history`, `tasks` (com `position` fracionária), `task_comments`, `task_history`, `calendar_events`, `document_categories`, `documents`.

**Financeiro e cobranças**
- `fee_contracts`: cliente, processo (opcional), valor total, nº de parcelas.
- `installments`: contrato, número, `amount`, `due_date`, `paid_amount` (`CHECK 0 <= paid_amount <= amount`).
- `installment_payments` (imutável): `installment_id`, `amount`, `paid_at`, forma, observação, `registered_by`.
- `payment_reversals` (imutável): `payment_id` **único**, `reason` (obrigatório), `reversed_by`, `reversed_at`.
- `transactions`: `kind` (`income|expense|income_reversal`), categoria, valor, data, vínculos; estornos geram linha `income_reversal` com `reverses_transaction_id`.
- `collections`: `installment_id`, `client_id`, `contract_id`, `case_id`, `stage`, `position`, `responsible_id`, `promised_date`, `closed_at`. Único parcial `(installment_id) WHERE closed_at IS NULL`. **Invariante:** `CHECK ((stage = 'received') = (closed_at IS NOT NULL))`.
- `collection_contacts`; `collection_stage_history` (`from_stage`, `to_stage`, `changed_by`, `reason`: `manual|payment|payment_reversal`) — imutável.

Etapas do Kanban de cobranças: `to_collect`, `first_contact`, `negotiating`, `awaiting_payment`, `payment_promised`, `overdue`, `received`.

## 8. Regras de negócio

### 8.1 Parcelas e pagamentos
- Parcelamento em `Decimal`; a soma é igual ao total e a diferença de dízima vai para a última parcela (1.000/3 = 333,33 + 333,33 + 333,34).
- Estado de pagamento: `pendente | parcial | paga` (derivado de `paid_amount`). **"Vencida" é calculada** (`due_date < hoje` na timezone da organização e não paga), independente de existir card.
- Pagamento acima do saldo é rejeitado. Todo registro de pagamento bloqueia a parcela (`SELECT … FOR UPDATE`).
- `paid_amount` = soma dos pagamentos **efetivos** (sem estorno), recalculada na mesma transação.

### 8.2 Cobranças
- **Enviar para cobrança:** manual e idempotente; exige saldo > 0; cria o card em `to_collect` com cliente, contrato e processo derivados da parcela **no servidor**. Se já existe card aberto, devolve o existente.
- **Pagamento integral** (com card aberto), numa única transação: card → `received`, `closed_at` preenchido, histórico (`reason=payment`), auditoria (`collection.auto_received`, `cause=payment_received`).
- **Pagamento parcial:** atualiza valor pago e saldo; o card permanece aberto na etapa atual.
- **Movimentação manual para `received` é bloqueada** (`422 COLLECTION_STAGE_RESTRICTED`); também no banco, pela invariante da seção 7.
- Nenhum card é criado automaticamente no vencimento.

### 8.3 Estorno/cancelamento de pagamento
- Permissão `finance:reverse`: apenas **Administrador** e **Financeiro**. Bloqueado fora do modo `full`.
- Motivo obrigatório. Nada é apagado: cria-se `payment_reversals` + transação `income_reversal`. Na V1, "cancelamento" e "estorno" são a mesma operação, e o estorno é do lançamento inteiro.
- Numa única transação: bloqueia a parcela → grava o estorno → recalcula `paid_amount` → se a quitação foi desfeita, a parcela reabre (estado derivado) e o card vinculado **reabre** (`closed_at` nulo) na etapa anterior registrada no histórico (`from_stage` do fechamento automático), no fim da coluna, com histórico `reason=payment_reversal`.
- Auditoria: `payment.reversed`, `installment.reopened`, `collection.reopened`. Qualquer falha reverte tudo (consistência entre financeiro e cobranças).

### 8.4 Solicitação de contratação e ativação
1. Usuário com `billing:request` (Administrador da organização) solicita um plano → `subscription_requests.status = pending`. **Não libera nada.**
2. Administrador da ByteSolutions vê a solicitação (`/api/platform/*`) e confirma o pagamento externo.
3. Aprovar (uma transação): solicitação `approved`; assinatura recebe plano, `status=active`, `started_at`, `current_period_end` (informado pelo administrador); auditoria (`subscription.activated`).
4. Rejeitar exige observação administrativa. O solicitante pode cancelar uma solicitação `pending`.
5. Sem gateway e sem cobrança fictícia na V1.

### 8.5 Suspensão administrativa
- Só o administrador da plataforma suspende e reativa, sempre com motivo; registra responsável e data/hora; auditoria `organization.suspended` / `organization.reactivated`.
- Efeito imediato (o modo é calculado por requisição), mesmo com assinatura ativa.
- Usuários da organização podem entrar e ver o aviso de suspensão; nada mais.
- Administradores da plataforma mantêm acesso a metadados da organização, assinatura, solicitações e histórico de suspensão para análise e resolução. ⚠️ Alcance exato em P2.

### 8.6 OAB
Cadastro de número e UF (validação de UF), por pessoa. Colegas da mesma organização enxergam a inscrição; o serviço restringe o acesso.

## 9. Matriz de funcionalidades por plano (V1)

| | Solo (R$ 49) | Escritório (R$ 99) | Professional (R$ 179) |
|---|---|---|---|
| Usuários / armazenamento | 1 / 2 GB | 5 / 10 GB | 15 / 50 GB |
| Clientes, processos, Kanban, agenda, documentos | ✅ | ✅ | ✅ |
| Financeiro básico + CRM de cobranças | ✅ | ✅ | ✅ |
| Dashboard | Básico | Completo | Completo (igual) |
| Gestão de equipe, atribuição, papéis por usuário | n/a | ✅ | ✅ |
| Relatórios básicos (9) + exportação CSV | ❌ | ✅ | ✅ |
| Histórico de atividades (tela) | ❌ | ✅ | ✅ |
| Recursos exclusivos | — | — | ❌ nenhum na V1 |

`plans.features`: `dashboard_full`, `reports`, `csv_export`, `activity_history`, `team_management`. Escritório e Professional têm flags idênticas; diferem em `limits`. Tudo por seed.

**Dashboard (uma única implementação):** `DashboardService` com registro de widgets; cada widget declara `key`, `required_feature`, `required_permission` e `compute(ctx)`. O backend devolve **só** os widgets liberados pelo plano **e** pelo papel; o frontend renderiza uma grade genérica.

| Plano | Widgets |
|---|---|
| Solo | clientes cadastrados, processos ativos, tarefas pendentes, tarefas atrasadas, próximos compromissos, resumo financeiro |
| Escritório / Professional | os do Solo + tarefas por responsável, processos por status, desempenho da equipe, receitas e despesas, contas vencidas, cobranças por etapa, honorários contratados, indicadores gerenciais |

"Desempenho da equipe" e "indicadores gerenciais" ainda não têm definição de cálculo (P7); serão especificados antes da Fase 6.

## 10. Auditoria (eventos mínimos)

Autenticação (login, falha, refresh reutilizado, troca de senha, recuperação) · convites · usuários e papéis · `subscription_request.created/approved/rejected/canceled` · `subscription.activated/changed` · `organization.suspended/reactivated` · `payment.registered/reversed` · `installment.reopened` · `collection.sent/auto_received/reopened/stage_changed` · `export.generated` · `document.uploaded/downloaded/deleted` · tentativas negadas de acesso entre tenants. Registros imutáveis; ações de administradores da plataforma têm `actor_type=platform`.

## 11. Exportação CSV

UTF-8 com BOM, separador `;`, decimal com vírgula, datas `dd/mm/aaaa`. **Colunas textuais** cujo valor (após espaços iniciais) comece com `=`, `+`, `-`, `@`, tab ou CR recebem prefixo `'`. **Colunas numéricas** vêm de `Decimal`, então `-50,00` legítimo não é alterado. Escape correto de aspas, `;` e quebras de linha. Respeita tenant, permissão, plano e filtros, e gera auditoria.

## 12. Plano de testes automatizados

Rodam a cada alteração. Nenhuma suíte conta como concluída sem execução bem-sucedida.

| Suíte | Verifica | Etapa |
|---|---|---|
| Fundação (2.0) | Montagem do DSN com caracteres especiais; agregação de health sem vazar segredos; endpoints `/api/health` e `/api/health/ready` | 2.0 |
| Isolamento | 404 entre tenants em todo endpoint com ID; FK composta; RLS (SQL direto retorna zero); documentos, exportações, dashboards e auditoria sem mistura; teste que enumera rotas | 2.2 em diante |
| Auth e sessão | Rotação e reuso de refresh, expiração, rate limit, sem enumeração de usuários | 2.3 |
| RBAC | Matriz papel × permissão | 2.4 |
| **Rotas permitidas em somente leitura** | Para cada modo (`full`, `read_only`, `suspended`) × cada rota da seção 6.3: resultado esperado; rota de escrita sem guarda reprova o build; GET não grava | 2.6 |
| **Solicitação e ativação de assinatura** | Criar pendente sem liberar recursos; aprovar ativa plano e período; rejeitar exige nota; cancelar só `pending`; escopo de plataforma; auditoria | 2.6 |
| **Suspensão administrativa** | Exige motivo; efeito imediato mesmo com assinatura ativa; login e aviso permitidos; negação do restante; reativação; admin da plataforma não lê dados de negócio; auditoria | 2.6 |
| **Diferenças de acesso entre planos** | Limites de usuários e de armazenamento (inclusive concorrência); flags por plano (`PLAN_FEATURE_UNAVAILABLE`); Escritório = Professional exceto limites | 2.6 e 6 |
| Financeiro | Parcelamento e dízimas; parcial, integral e acima do saldo; pagamento duplo concorrente; "vencida" na timezone da organização; independência entre vencida e card | 5 |
| **Estorno de pagamento** | Só Administrador/Financeiro; motivo obrigatório; nada apagado; transação de estorno; `paid_amount` recalculado; parcela reaberta; bloqueado fora de `full`; triggers de imutabilidade | 5 |
| **Reabertura de cobrança** | Card volta à etapa anterior pelo histórico; histórico e auditoria; atomicidade (falha reverte tudo); estorno parcial de quitação não reabre | 5 |
| **Bloqueio de movimentação manual para Recebido** | API devolve 422; invariante do banco impede o estado inválido; pagamento parcial não fecha; cards em `received` só saem por estorno | 5 |
| Cobranças | "Enviar para cobrança" idempotente; um card aberto por parcela; parcela paga rejeitada; vínculos derivados no servidor; nenhum card automático | 5 |
| Dashboard | Widgets por plano **e** papel; valores batem com os dados; uma única implementação | 6 |
| CSV | BOM, `;`, vírgula; payloads de injeção; numéricos negativos intactos; permissão e plano; auditoria | 6 |
| Documentos | Magic bytes, extensão, tamanho, quota, expiração da URL, acesso entre tenants | 4 |
| OAB | UF, unicidade, múltiplas inscrições, visibilidade | 2.4 |
| Migrations/seeds | Upgrade e downgrade; seeds idempotentes | todas |

## 13. Fases e status

| Fase / Etapa | Entrega | Status |
|---|---|---|
| 1 | Planejamento e arquitetura | ✅ este documento |
| 2.0 | Docker Compose (PostgreSQL, Redis, backend, frontend, Nginx), Makefile, `.env.example`, README Fedora | Implementada; execução no Docker pendente na máquina do responsável (ver README) |
| 2.1 | Núcleo (config, DB, Alembic, logging, erros) | Não iniciada |
| 2.2 | Tenancy + RLS + primeiros testes de isolamento | Não iniciada |
| 2.3 | Autenticação | Não iniciada |
| 2.4 | Usuários, convites, papéis, OAB (matriz papel × permissão submetida antes) | Não iniciada |
| 2.5 | Frontend base (inclui Tailwind) | Não iniciada |
| 2.6 | Billing, trial, PlanGuard, solicitações, suspensão | Não iniciada |
| 3 | CRM e processos | Não iniciada |
| 4 | Kanban/tarefas, agenda, documentos | Não iniciada |
| 5 | Financeiro, estorno, cobranças | Não iniciada |
| 5.5 | Celery e notificações (mediante aprovação) | Não iniciada |
| 6 | Dashboard, relatórios, CSV | Não iniciada |
| 7 | Demonstração | Não iniciada |

## 14. Pendências abertas

| # | Pendência | Recomendação |
|---|---|---|
| P1 | Cards em `received` podem ser movidos manualmente para fora? | Não: só reabrem por estorno |
| P2 | Alcance do "acesso administrativo" durante suspensão | Plataforma vê metadados, assinatura, solicitações e histórico de suspensão, **sem** dados de negócio; Administrador do escritório entra e vê o aviso. Definir se, durante a suspensão, ele poderá exportar os próprios dados (direito do titular/LGPD) |
| P3 | Detalhes de `subscription_requests` | Uma solicitação `pending` por organização; campos `resolved_by/at` |
| P4 | Armazenamento S3 em dev e produção | O MinIO Community deixou de ser mantido; escolher alternativa antes da Fase 4 (ver mensagem de entrega) |
| P5 | `docker-compose.prod.yml` (previsto na estrutura aprovada) | Entregar ao final da Fase 2, para testar o deploy no VPS cedo |
| P6 | MFA para administradores da plataforma | Recomendado; fora do escopo até aprovação |
| P7 | Definição de "desempenho da equipe" e "indicadores gerenciais" | Especificar antes da Fase 6 |
