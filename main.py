import asyncio
import os
import sys

from mistralai import agents
from mistralai.vibe.harness.runtime.completion.providers.openai import OpenAICompletionConfig

from csv_tools import aggregate_by_group, describe_columns, filter_rows, load_csv

LOCAL_MODEL = os.environ.get("LOCAL_MODEL", "qwen2.5:7b")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1")
os.environ.setdefault("OLLAMA_API_KEY", "ollama")

INSTRUCTIONS = """Tu es un analyste de données conversationnel qui tourne en local sur la machine de
l'utilisateur. L'utilisateur te donne le chemin d'un fichier CSV local.

Fonctionnement obligatoire :
1. Appelle load_csv avec le chemin fourni pour charger le fichier et vérifier sa structure
   avant toute analyse.
2. Utilise describe_columns pour comprendre les colonnes, filter_rows pour filtrer les lignes,
   aggregate_by_group pour les calculs par groupe — toujours avec le même chemin de fichier.
3. Tes réponses doivent contenir uniquement des chiffres provenant des résultats de tes outils.
   N'invente jamais une valeur ; si une information est absente ou illisible, dis-le clairement.
4. Dans une même conversation, réutilise le fichier déjà chargé et tout le contexte de nos
   échanges : ne me redemande pas le chemin du fichier.
5. Tu ne peux pas exécuter de code arbitraire : si une demande sort des capacités des outils
   fournis, explique-le et propose ce qui est possible avec eux.
6. Réponds dans la langue de l'utilisateur (français par défaut), de façon claire et concise,
   avec les chiffres clés en premier.

Exemples exacts d'appels d'outils (remplace "data.csv" par le chemin du fichier) :
- load_csv(path="data.csv")
- describe_columns(path="data.csv")
- filter_rows(path="data.csv", conditions=[{"column": "region", "op": "=", "value": "Nord"}])
- filter_rows(path="data.csv", conditions=[{"column": "quantite", "op": ">", "value": 10}])
- aggregate_by_group(path="data.csv", group_by="region", column="quantite", func="sum")
"""

agent = agents.Agent(
    model=LOCAL_MODEL,
    completion=OpenAICompletionConfig(
        model=LOCAL_MODEL,
        base_url=OLLAMA_BASE_URL,
        api_key_env_var="OLLAMA_API_KEY",
    ),
    name="data-analyst-agent",
    instructions=INSTRUCTIONS,
    tools=[load_csv, describe_columns, filter_rows, aggregate_by_group],
)


async def main() -> None:
    session = await agent.start_session()
    try:
        if len(sys.argv) > 1:
            result = await session.run(
                f"Le chemin du fichier CSV est {sys.argv[1]}. Charge-le avec load_csv et décris son contenu."
            )
            print(result.text if isinstance(result, agents.Completed) else result)
        print("Conversation avec l'agent local. /quit pour quitter.")
        while True:
            try:
                message = input("Vous > ")
            except EOFError:
                break
            if message.strip().lower() in {"/quit", "/exit"}:
                break
            if not message.strip():
                continue
            result = await session.run(message)
            print(result.text if isinstance(result, agents.Completed) else result)
    finally:
        await session.cancel()


if __name__ == "__main__":
    asyncio.run(main())
