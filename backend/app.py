from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import date
from backend.repo.db import get_conn, init_db
from backend.core.rules import Transacao, validar_transacao

app = FastAPI(title="Finança API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

# ---- Schemas Pydantic ----
class ContaIn(BaseModel):  nome: str = Field(min_length=1)
class ContaOut(ContaIn):   id: int

class CategoriaIn(BaseModel):
    nome: str
    tipo: str  # "receita" | "despesa"

class CategoriaOut(CategoriaIn):
    id: int

class TransacaoIn(BaseModel):
    data: date
    conta_id: int
    categoria_id: int
    descricao: str = ""
    valor: float

class TransacaoOut(TransacaoIn):
    id: int

init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/contas", response_model=ContaOut)
def criar_conta(body: ContaIn):
    con = get_conn(); cur = con.cursor()
    try:
        cur.execute("INSERT INTO contas(nome) VALUES (?)", (body.nome,))
        con.commit()
        return {"id": cur.lastrowid, **body.model_dump()}
    except Exception as e:
        raise HTTPException(400, f"Erro ao criar conta: {e}")
    finally:
        con.close()

@app.get("/contas", response_model=list[ContaOut])
def listar_contas():
    con = get_conn(); cur = con.cursor()
    rows = cur.execute("SELECT id, nome FROM contas ORDER BY nome").fetchall()
    con.close()
    return [dict(r) for r in rows]

@app.post("/categorias", response_model=CategoriaOut)
def criar_categoria(body: CategoriaIn):
    if body.tipo not in ("receita","despesa"):
        raise HTTPException(400, "Tipo deve ser 'receita' ou 'despesa'")
    con = get_conn(); cur = con.cursor()
    cur.execute("INSERT INTO categorias(nome, tipo) VALUES (?,?)", (body.nome, body.tipo))
    con.commit()
    out = {"id": cur.lastrowid, **body.model_dump()}
    con.close()
    return out

@app.get("/categorias", response_model=list[CategoriaOut])
def listar_categorias():
    con = get_conn(); cur = con.cursor()
    rows = cur.execute("SELECT id, nome, tipo FROM categorias ORDER BY nome").fetchall()
    con.close()
    return [dict(r) for r in rows]

@app.post("/transacoes", response_model=TransacaoOut)
def criar_transacao(body: TransacaoIn):
    con = get_conn(); cur = con.cursor()
    # Descobre tipo da categoria para validar sinal
    cat = cur.execute("SELECT tipo FROM categorias WHERE id=?", (body.categoria_id,)).fetchone()
    if not cat:
        con.close()
        raise HTTPException(404, "Categoria não encontrada")
    try:
        validar_transacao(
            Transacao(body.data, body.conta_id, body.categoria_id, body.descricao, body.valor),
            cat["tipo"]
        )
    except ValueError as e:
        con.close()
        raise HTTPException(400, str(e))

    # Verifica conta
    ok_conta = cur.execute("SELECT 1 FROM contas WHERE id=?", (body.conta_id,)).fetchone()
    if not ok_conta:
        con.close()
        raise HTTPException(404, "Conta não encontrada")

    cur.execute("""
        INSERT INTO transacoes(data, conta_id, categoria_id, descricao, valor)
        VALUES (?,?,?,?,?)
    """, (body.data.isoformat(), body.conta_id, body.categoria_id, body.descricao, body.valor))
    con.commit()
    out = {"id": cur.lastrowid, **body.model_dump()}
    con.close()
    return out

@app.get("/transacoes", response_model=list[TransacaoOut])
def listar_transacoes(inicio: str, fim: str):
    con = get_conn(); cur = con.cursor()
    rows = cur.execute("""
        SELECT id, data, conta_id, categoria_id, descricao, valor
        FROM transacoes
        WHERE date(data) BETWEEN date(?) AND date(?)
        ORDER BY date(data), id
    """, (inicio, fim)).fetchall()
    con.close()
    return [dict(r) for r in rows]

@app.get("/saldos/{conta_id}")
def saldo_conta(conta_id: int):
    con = get_conn(); cur = con.cursor()
    row = cur.execute("SELECT COALESCE(SUM(valor),0) AS saldo FROM transacoes WHERE conta_id=?",(conta_id,)).fetchone()
    con.close()
    return {"conta_id": conta_id, "saldo": round(float(row["saldo"]),2)}

@app.get("/resumo/{yyyy_mm}")
def resumo_mensal(yyyy_mm: str):
    con = get_conn(); cur = con.cursor()
    rows = cur.execute("""
        SELECT t.valor, c.tipo
        FROM transacoes t
        JOIN categorias c ON c.id = t.categoria_id
        WHERE strftime('%Y-%m', t.data) = ?
    """, (yyyy_mm,)).fetchall()
    con.close()
    receitas = sum(r["valor"] for r in rows if r["tipo"]=="receita")
    despesas = sum(r["valor"] for r in rows if r["tipo"]=="despesa")
    return {
        "receitas": round(receitas,2),
        "despesas": round(abs(despesas),2),
        "saldo": round(receitas+despesas,2)
    }
