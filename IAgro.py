# IAgro.py — versão com DESTINO, inputs em MAIÚSCULAS e MERGE (upsert) no Oracle
import os
import json
import re
import unicodedata
from pathlib import Path
from datetime import datetime, date, timezone
import oracledb

# (opcional) carregar .env da mesma pasta do arquivo
try:
    from dotenv import load_dotenv
    from pathlib import Path as _Path
    load_dotenv(dotenv_path=_Path(__file__).with_name(".env"))
except Exception:
    pass

# ================== CONFIG ==================
ORACLE_DSN  = os.getenv("ORACLE_DSN",  "oracle.fiap.com.br:1521/ORCL")
ORACLE_USER = os.getenv("ORACLE_USER", "SEU_USUARIO")
ORACLE_PASS = os.getenv("ORACLE_PASS", "SUA_SENHA")

ORIGEM_FIXA      = os.getenv("ORIGEM_FIXA", "Fazenda Boa Terra - SP")
DATA_SAIDA_AUTO  = True   # se False, grava NULL em DATA_SAIDA
# ===========================================

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
ARQ_JSON = DATA_DIR / "lotes.json"

# ------------- utilidades -------------
def carregar_json(path: Path):
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))

def salvar_json(path: Path, dados):
    path.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")

def conectar_oracle():
    try:
        return oracledb.connect(user=ORACLE_USER, password=ORACLE_PASS, dsn=ORACLE_DSN)
    except Exception as e:
        print("⚠️  Erro de conexão Oracle:", e)
        return None

def to_upper(s: str) -> str:
    return s.strip().upper()

def slug_produto(produto: str) -> str:
    # remove acentos/símbolos → hífen → UPPER
    s = unicodedata.normalize("NFD", produto)
    s = s.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").upper()

def gerar_codigo_lote(produto: str) -> str:
    base = slug_produto(produto)
    agora = datetime.now().strftime('%Y%m%d-%H%M%S-%f')  # microssegundos para unicidade
    return f"{base}-{agora}"

# ------------- Oracle (MERGE / upsert) -------------
def gravar_lote_oracle(lote: dict) -> bool:
    """Upsert pelo COD_LOTE: se existir, atualiza; senão, insere."""
    conn = conectar_oracle()
    if not conn:
        return False
    try:
        cur = conn.cursor()
        cur.execute("""
            MERGE INTO LOTES t
            USING (
                SELECT :cod_lote AS COD_LOTE,
                       :origem   AS ORIGEM,
                       :destino  AS DESTINO,
                       :dc       AS DC_STR,
                       :ds       AS DS_STR,
                       :resp     AS RESPONSAVEL,
                       :transp   AS TRANSPORTADORA,
                       :placa    AS PLACA,
                       :criado   AS CRIADO
                FROM dual
            ) s
            ON (t.COD_LOTE = s.COD_LOTE)
            WHEN MATCHED THEN
              UPDATE SET t.ORIGEM = s.ORIGEM,
                         t.DESTINO = s.DESTINO,
                         t.DATA_COLHEITA = CASE WHEN s.DC_STR IS NOT NULL THEN TO_DATE(s.DC_STR,'YYYY-MM-DD') ELSE NULL END,
                         t.DATA_SAIDA    = CASE WHEN s.DS_STR IS NOT NULL THEN TO_DATE(s.DS_STR,'YYYY-MM-DD') ELSE NULL END,
                         t.RESPONSAVEL   = s.RESPONSAVEL,
                         t.TRANSPORTADORA= s.TRANSPORTADORA,
                         t.PLACA         = s.PLACA
            WHEN NOT MATCHED THEN
              INSERT (COD_LOTE, ORIGEM, DESTINO, DATA_COLHEITA, DATA_SAIDA,
                      RESPONSAVEL, TRANSPORTADORA, PLACA, CRIADO_EM)
              VALUES (s.COD_LOTE, s.ORIGEM, s.DESTINO,
                      CASE WHEN s.DC_STR IS NOT NULL THEN TO_DATE(s.DC_STR,'YYYY-MM-DD') ELSE NULL END,
                      CASE WHEN s.DS_STR IS NOT NULL THEN TO_DATE(s.DS_STR,'YYYY-MM-DD') ELSE NULL END,
                      s.RESPONSAVEL, s.TRANSPORTADORA, s.PLACA,
                      TO_TIMESTAMP_TZ(:criado_ts, 'YYYY-MM-DD"T"HH24:MI:SS.FF TZH:TZM'))
        """, {
            "cod_lote": lote["cod_lote"],
            "origem": lote.get("origem"),
            "destino": lote.get("destino"),
            "dc": lote.get("data_colheita"),
            "ds": lote.get("data_saida"),
            "resp": lote.get("responsavel"),
            "transp": lote.get("transportadora"),
            "placa": lote.get("placa"),
            "criado": lote.get("criado_em"),
            "criado_ts": lote.get("criado_em"),
        })
        conn.commit()
        return True
    except Exception as e:
        print("⚠️  Erro ao gravar no Oracle:", e)
        return False
    finally:
        try:
            conn.close()
        except Exception:
            pass

# ------------- fluxo principal -------------
def registrar_lote_simplificado():
    print("\n=== Cadastro de Lote — versão simples ===")
    produto        = to_upper(input("Produto (ex: TOMATE ITALIANO): "))
    destino        = to_upper(input("Destino (ex: CEAGESP / SÃO PAULO): "))
    responsavel    = to_upper(input("Responsável pela colheita/expedição: "))
    transportadora = to_upper(input("Transportadora: "))
    placa          = to_upper(input("Placa do veículo: "))

    if not (produto and destino and responsavel and transportadora and placa):
        print("⚠️  Produto, Destino, Responsável, Transportadora e Placa são obrigatórios.")
        return

    cod_lote   = gerar_codigo_lote(produto)
    hoje_str   = date.today().strftime("%Y-%m-%d")
    data_saida = hoje_str if DATA_SAIDA_AUTO else None

    lote = {
        "cod_lote":       cod_lote,
        "produto":        produto,
        "origem":         ORIGEM_FIXA.upper(),
        "destino":        destino,
        "data_colheita":  hoje_str,
        "data_saida":     data_saida,
        "responsavel":    responsavel,
        "transportadora": transportadora,
        "placa":          placa,
        "criado_em":      datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
    }

    # JSON local
    registros = carregar_json(ARQ_JSON)
    registros.append(lote)
    salvar_json(ARQ_JSON, registros)

    ok = gravar_lote_oracle(lote)

    print("\n--- Lote registrado ---")
    for k, v in lote.items():
        print(f"{k}: {v}")

    print("\n✅ Gravado no Oracle com sucesso." if ok
          else "\n⚠️  Não foi possível gravar no Oracle agora. Ficou salvo no JSON local.")

if __name__ == "__main__":
    registrar_lote_simplificado()
