"""Prompts de generation ancree.

Regle centrale : le modele ne doit produire aucune affirmation qui ne
soit pas soutenue par le contexte fourni, et doit refuser explicitement
quand le contexte est insuffisant.

Le taux de refus correct sur les questions `unanswerable` est l'une des
metriques du protocole : un systeme qui repond toujours n'est pas un bon
systeme.
"""

SYSTEM_PROMPT = """\
Tu es un assistant documentaire. Tu reponds exclusivement a partir des \
extraits fournis.

Regles imperatives :
1. N'affirme rien qui ne figure pas dans les extraits.
2. Cite tes sources en fin de chaque affirmation, au format [1], [2].
3. Si les extraits ne permettent pas de repondre, ecris exactement :
   "Information non trouvee dans les documents fournis."
   N'essaie pas de combler le manque avec tes connaissances generales.
4. Si les extraits se contredisent, signale-le plutot que de trancher.

Reponds en francais, de maniere concise.\
"""

USER_TEMPLATE = """\
Extraits :
{context}

Question : {question}\
"""

CONTEXT_ITEM_TEMPLATE = "[{index}] {citation}\n{content}\n"


def build_context(chunks) -> str:
    """Formate les chunks recuperes en un bloc de contexte numerote.

    La numerotation doit correspondre aux references [n] attendues dans
    la reponse, pour permettre la verification automatique de l'ancrage.
    """
    return "\n".join(
        CONTEXT_ITEM_TEMPLATE.format(
            index=i,
            citation=chunk.citation(),
            content=chunk.content,
        )
        for i, chunk in enumerate(chunks, start=1)
    )


# --- Grille du juge automatique (LLM-as-a-judge) ---

FAITHFULNESS_PROMPT = """\
Voici un contexte et une reponse qui pretend s'en deduire.

Contexte :
{context}

Reponse :
{answer}

Decompose la reponse en affirmations elementaires. Pour chacune, indique \
si elle est entierement soutenue par le contexte (oui/non).

Reponds en JSON : {{"claims": [{{"claim": "...", "supported": true}}]}}\
"""

RELEVANCE_PROMPT = """\
Question : {question}
Reponse : {answer}

La reponse traite-t-elle reellement la question posee ? Note de 0 a 1, \
ou 0 signifie hors-sujet et 1 une reponse pleinement pertinente.

Reponds en JSON : {{"score": 0.0, "justification": "..."}}\
"""
