# data-analyst-agent — version locale (Ollama / open source)

Analyste de données conversationnel qui tourne **100 % en local**, sans clé API Mistral,
sans plan payant et sans envoi de données : le modèle open source tourne sur votre machine
via [Ollama](https://ollama.com), et les fichiers CSV restent sur votre disque.

Donnez-lui le chemin d'un fichier CSV local et posez vos questions en langage naturel.
Il répond avec des chiffres réels calculés par des outils fixes — **aucune exécution de code
arbitraire**, pas de sandbox. Les questions de suivi dans la même conversation réutilisent
le fichier et le contexte, sans que vous ayez à vous réexpliquer.

## Prérequis

1. Installer [Ollama](https://ollama.com) et le démarrer.
2. Télécharger un modèle **avec support du tool calling**, par exemple :

   ```bash
   ollama pull qwen2.5:7b
   ```

   Alternatives : `llama3.1:8b`, `qwen2.5:14b` (plus précis, plus gourmand).

## Configuration (variables d'environnement, toutes optionnelles)

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `LOCAL_MODEL` | `qwen2.5:7b` | Nom du modèle Ollama |
| `OLLAMA_BASE_URL` | `http://localhost:11434/v1` | Endpoint OpenAI-compatible d'Ollama |
| `OLLAMA_API_KEY` | `ollama` (automatique) | Ollama n'exige pas de clé, une valeur factice suffit |

## Utilisation

```bash
uv sync
uv run pytest                                    # tests des outils
uv run python main.py /chemin/vers/votre.csv     # conversation interactive
```

Au premier message, l'agent charge le fichier avec `load_csv` et en décrit le contenu ;
ensuite vous pouvez enchaîner :

```
Vous > quelle est la colonne avec le plus de valeurs manquantes ?
Vous > filtre les lignes où quantite > 10
Vous > fais la somme de quantite par region
```

`/quit` pour quitter. Vous pouvez aussi passer le chemin du CSV plus tard dans la conversation.

## Outils fixes (pandas)

- `load_csv(path)` — structure du fichier : lignes, colonnes, types, aperçu.
- `describe_columns(path)` — par colonne : type, valeurs manquantes, stats (min/max/mean,
  valeurs les plus fréquentes pour le texte).
- `filter_rows(path, conditions)` — filtrage AND (=, !=, >, >=, <, <=, in, not in, contains).
- `aggregate_by_group(path, group_by, column, func)` — une agrégation à la fois
  (sum/mean/min/max/count/std) par valeurs d'une colonne ; à appeler plusieurs fois si besoin.

Le modèle choisit seulement **quels outils appeler** : il n'écrit jamais de code.

## Limites

- Le modèle local est moins fiable que les grands modèles pour les appels d'outils :
  si les appels sont incorrects, essayez un modèle plus grand (`qwen2.5:14b`).
- Fichiers CSV limités à 5 Mo par outil ; les résultats groupés sont plafonnés à 100 groupes.
- Tout est local : pas de sessions hébergées, pas de traces côté Mistral.
