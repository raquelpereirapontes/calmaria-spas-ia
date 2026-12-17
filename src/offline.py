"""Cliente OpenAI SIMULADO para testar os scripts sem chave de API.

Os resultados gerados neste modo NÃO são avaliações reais: as respostas e as
notas são produzidas por regras fixas, apenas para exercitar todos os caminhos
do código (acerto e erro de intenção, notas altas e baixas, erro de parsing do
juiz, fallback e rejulgamento).
"""
import re
from types import SimpleNamespace

import pandas as pd

from config import DATASET_PATH

_DF = pd.read_csv(DATASET_PATH)
_RESPOSTAS = dict(zip(_DF.pergunta_cliente.str.strip(), _DF.resposta_esperada))
_IDS = dict(zip(_DF.pergunta_cliente.str.strip(), _DF.id))

GENERICA = "Temos vários tratamentos disponíveis. Entre em contato para mais informações."
IDS_RESPOSTA_GENERICA = {5, 22, 43}   # simulam respostas fracas do prompt atual
ID_JUIZ_MAL_FORMATADO = 9             # simula juiz fora do formato SCORE: X | REASON


def _resposta(conteudo: str):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=conteudo))])


def _intencao(pergunta: str) -> str:
    p = pergunta.lower()
    regras = [
        ("cancelar_agendamento", ["cancelar"]),
        ("reclamar", ["horrível", "grosseira", "danificou", "suja", "alergia", "hematoma", "sumiu"]),
        ("consultar_preco", ["quanto custa", "valor", "pacote de spa day"]),
        ("agendar_horario", ["agendar", "trocar"]),       # "remarcar" fica de fora de propósito
        ("tirar_duvida", ["o que é", "o que inclui", "diferença", "como funciona", "benefícios", "aceitam", "fazem"]),
        ("recomendar_tratamento", ["quero", "recomendam", "indicam"]),
    ]
    for intencao, termos in regras:
        if any(t in p for t in termos):
            return intencao
    return "others"


def _palavras(texto: str) -> set[str]:
    return set(re.findall(r"\w{4,}", texto.lower()))


class _Completions:
    def create(self, model, messages, **kwargs):
        system, user = messages[0]["content"], messages[1]["content"]
        if "Classificação de intenção" in system:
            return _resposta(_intencao(user))
        if "Juiz de qualidade" in system:
            pergunta = user.split("Pergunta do cliente:")[1].split("\n")[0].strip()
            esperada = user.split("Resposta esperada:")[1].split("Resposta gerada:")[0]
            gerada = user.split("Resposta gerada:")[1]
            if _IDS.get(pergunta) == ID_JUIZ_MAL_FORMATADO and "Próximo passo" not in gerada:
                return _resposta("Nota 4 de 5. A resposta é adequada.")
            cobertura = len(_palavras(esperada) & _palavras(gerada)) / max(len(_palavras(esperada)), 1)
            nota = 1 + round(cobertura * 4)
            return _resposta(f"SCORE: {nota} | REASON: cobertura simulada de {cobertura:.0%} da referência")
        esperada = _RESPOSTAS.get(user.strip(), GENERICA)
        if "versão aprimorada" in system:
            return _resposta(f"{esperada} Próximo passo: posso reservar um horário para você?")
        if "Calmaria Spas" in system and _IDS.get(user.strip()) not in IDS_RESPOSTA_GENERICA:
            return _resposta(esperada)
        return _resposta(GENERICA)


class FakeOpenAI:
    def __init__(self):
        self.chat = SimpleNamespace(completions=_Completions())
