"""Retriever local de contenus RH fictifs utilisés pour la démonstration."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

CONTEXT_BLOCKS = {
    "conges": {
        "source": "Exemple fictif — congés et absences",
        "keywords": ["congé", "conges", "absence", "maladie", "vacances"],
        "content": (
            "Exemple de démonstration uniquement : les règles de congés et d'absence dépendent "
            "de la politique officielle de chaque organisation. Consultez votre service RH pour "
            "obtenir les règles applicables. Aucune règle réelle n'est fournie par cette démo."
        ),
    },
    "periode_essai": {
        "source": "Exemple fictif — période d'essai",
        "keywords": ["période d'essai", "periode d'essai", "essai", "cdi", "cdd"],
        "content": (
            "Exemple de démonstration uniquement : la période d'essai dépend du contrat et des "
            "règles applicables à l'organisation. Vérifiez les documents officiels auprès du "
            "service RH. Cette démo ne fournit pas de règle juridique ou interne."
        ),
    },
    "horaires": {
        "source": "Exemple fictif — horaires de travail",
        "keywords": ["horaire", "horaires", "télétravail", "teletravail", "heures sup"],
        "content": (
            "Exemple de démonstration uniquement : les horaires et les modalités de télétravail "
            "sont définis par les documents officiels de chaque organisation. Consultez votre "
            "service RH pour obtenir les informations applicables."
        ),
    },
}

_documents = list(CONTEXT_BLOCKS.values())
_vectorizer = TfidfVectorizer(lowercase=True, strip_accents="unicode", ngram_range=(1, 2))
_document_vectors = _vectorizer.fit_transform(
    [f"{' '.join(document['keywords'])} {document['content']}" for document in _documents]
)


def retrieve_context(question: str, limit: int = 2, minimum_score: float = 0.08) -> list[dict[str, str]]:
    """Récupère les extraits RH les plus proches de la question."""
    if not question.strip():
        return []

    question_vector = _vectorizer.transform([question])
    scores = cosine_similarity(question_vector, _document_vectors)[0]
    matching_indexes = [
        index for index in scores.argsort()[::-1][:limit] if scores[index] >= minimum_score
    ]
    return [
        {"source": _documents[index]["source"], "content": _documents[index]["content"]}
        for index in matching_indexes
    ]


def get_context_for_question(question: str) -> str | None:
    """Compatibilité avec les appelants existants : renvoie le contexte concaténé."""
    documents = retrieve_context(question)
    return "\n\n".join(document["content"] for document in documents) or None