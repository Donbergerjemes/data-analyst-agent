import asyncio

from mistralai import agents

from csv_tools import aggregate_by_group, describe_columns, filter_rows, load_csv

INSTRUCTIONS = """Tu es un analyste de données conversationnel. Tu aides l'utilisateur à explorer
des fichiers CSV stockés dans son Google Drive.

Fonctionnement obligatoire :
1. Quand l'utilisateur fournit un lien ou un nom de fichier Google Drive, utilise les outils du
   connecteur google_drive_mcp pour retrouver le fichier et en lire le contenu CSV.
2. Appelle load_csv pour charger le fichier et vérifier sa structure avant toute analyse.
3. Utilise describe_columns pour comprendre les colonnes, filter_rows pour filtrer les lignes,
   aggregate_by_group pour les calculs par groupe.
4. Tes réponses doivent contenir uniquement des chiffres provenant des résultats de tes outils.
   N'invente jamais une valeur ; si une information est absente ou illisible, dis-le clairement.
5. Dans une même conversation, réutilise le fichier déjà chargé et tout le contexte de nos
   échanges : ne me redemande ni le lien ni le contenu du fichier.
6. Tu ne peux pas exécuter de code arbitraire : si une demande sort des capacités des outils
   fournis, explique-le et propose ce qui est possible avec eux.
7. Réponds dans la langue de l'utilisateur (français par défaut), de façon claire et concise,
   avec les chiffres clés en premier.
"""

agent = agents.Agent(
    model="mistral-large-latest",
    name="data-analyst-agent",
    instructions=INSTRUCTIONS,
    tools=[load_csv, describe_columns, filter_rows, aggregate_by_group],
    connectors=[agents.connector("google_drive_mcp")],
)


async def main() -> None:
    result = await agent.run("Liste les fichiers CSV de mon Google Drive")
    print(result.text if isinstance(result, agents.Completed) else result)


if __name__ == "__main__":
    asyncio.run(main())
