from dataclasses import dataclass
from datetime import date

@dataclass
class Transacao:
    data: date
    conta_id: int
    categoria_id: int
    descricao: str
    valor: float

def validar_transacao(tr: Transacao, tipo_categoria: str) -> None:
    if tipo_categoria not in ("receita", "despesa"):
        raise ValueError("Tipo de categoria inválido.")
    if tr.valor == 0:
        raise ValueError("Valor não pode ser zero.")
    # Regra simples: sinal consistente com o tipo
    if tipo_categoria == "receita" and tr.valor < 0:
        raise ValueError("Receita não pode ter valor negativo.")
    if tipo_categoria == "despesa" and tr.valor > 0:
        raise ValueError("Despesa não pode ter valor positivo.")
