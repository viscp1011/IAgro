IAgro — Rastreabilidade de Lotes

Nome do grupo: (preencha aqui)

👩‍💻 Integrantes:

Vitorio Paciulo

👨‍🏫 Professores:

Tutor(a):

Ana Cristina dos Santos

Coordenador(a):

André Godoi Chiovato

🧾 Descrição

O IAgro é uma primeira versão de solução simples para rastreabilidade de lotes no agronegócio.
Quando um lote é colhido e sai da fazenda, o operador informa produto, destino, responsável, transportadora e placa diretamente no terminal. O sistema:

gera automaticamente um código de lote único (produto + timestamp com microssegundos);

normaliza todos os inputs em MAIÚSCULAS para padronização;

registra os dados em arquivo local JSON (backup e auditoria);

realiza MERGE (upsert) no Oracle via oracledb (insere se não existe, atualiza se já existir), garantindo a persistência no banco e evitando erros de duplicidade.

A proposta endereça uma dor recorrente do agro: organizar a saída do lote com dados mínimos de rastreabilidade (origem, datas, destino e logística) de forma objetiva e robusta.

▶️ Como executar o código
Pré-requisitos

Python 3.10+

Biblioteca oracledb (pip install oracledb)

python-dotenv para ler o .env (pip install python-dotenv)

Acesso a um Oracle (FIAP) com conexão válida

1) Criar a estrutura de banco (uma vez)

No SQL Developer, logado com o mesmo usuário que será usado pelo app, rode scripts/create_tables.sql.
Isso cria:

LOTES (tabela)

LOTES_SEQ (sequência)

LOTES_BI (trigger que preenche ID automaticamente)

2) Configurar variáveis de ambiente

Copie config/.env.example para .env (na mesma pasta do IAgro.py) e ajuste:

ORACLE_DSN=oracle.fiap.com.br:1521/ORCL
ORACLE_USER=SEU_USUARIO
ORACLE_PASS=SUA_SENHA
ORIGEM_FIXA=Fazenda Boa Terra - SP

3) Instalar dependências
pip install oracledb python-dotenv

4) Executar a aplicação
python src/IAgro.py


Preencha os campos solicitados; tudo é salvo em data/lotes.json e gravado no Oracle via MERGE.

5) Conferir no Oracle
SELECT ID, COD_LOTE, ORIGEM, DESTINO, DATA_COLHEITA, DATA_SAIDA,
       RESPONSAVEL, TRANSPORTADORA, PLACA
FROM LOTES
ORDER BY ID DESC;

Troubleshooting rápido

ORA-01017 → verifique USER/PASS/DSN no .env.

ORA-00942 → rode create_tables.sql no usuário correto.

ORA-00001 → código de lote já existe; a app usa MERGE (atualiza). Gere um novo ou edite campos.

🧪 Requisitos técnicos contemplados (disciplina)

Subalgoritmos: funções conectar_oracle, gravar_lote_oracle, gerar_codigo_lote, etc.

Estruturas de dados: dicionários, listas, normalização de strings, datas.

Manipulação de arquivos: leitura/escrita JSON (data/lotes.json).

Conexão com banco de dados: oracledb, MERGE no Oracle, sequência + trigger.

🕒 Histórico de lançamentos

0.1.0 – 13/10/2025
Primeira versão funcional: cadastro de lote (produto, destino, responsável, transportadora, placa), normalização em MAIÚSCULAS, geração automática de código, JSON local e MERGE no Oracle.

Contatos

Grupo: vitorioscp@gmail.com
