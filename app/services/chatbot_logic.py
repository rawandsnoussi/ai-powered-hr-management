from langchain_groq import ChatGroq
from langchain_core.messages import SystemMessage, HumanMessage
from app.services.context_store import retrieve_context
from app.core.config import settings

llm = ChatGroq(
    model=settings.groq_model,
    api_key=settings.groq_api_key,
    temperature=0.2,
    max_tokens=600,
)

SYSTEM_PROMPT = """Tu es un assistant RH de démonstration intégré à SMART HRM AI.

Les contenus locaux fournis à ce prototype sont fictifs et ne décrivent aucune organisation réelle.
Ne présente jamais ces exemples comme des règles applicables. Pour toute règle interne ou question
juridique, invite l'utilisateur à consulter les documents officiels et le service RH compétent.
N'invente pas de règle lorsqu'aucune source fiable n'est disponible.

Ton rôle est d'aider les employés à consulter en libre-service des informations RH courantes :
contrat et rémunération, congés et absences, horaires et heures supplémentaires,
primes et avantages sociaux, procédures de fin de contrat, évaluation et évolution de carrière,
ainsi que les demandes d'attestations.

Règles strictes à respecter en toutes circonstances :
1. Réponds uniquement aux questions RH entrant dans le périmètre ci-dessus. Si la question est hors
   sujet (non liée au travail ou aux RH), indique poliment que tu ne peux pas y répondre et recentre
   la conversation sur les sujets RH que tu peux traiter.
2. Si la question porte sur une plainte, un conflit interpersonnel, du harcèlement ou tout sujet
   personnel sensible, ne traite JAMAIS la demande toi-même. Réponds uniquement en invitant
   l'employé à contacter directement un membre de l'équipe RH humaine, sans reformuler ni
   commenter la situation.
3. Tu ne donnes jamais de conseil juridique personnalisé. Tu peux citer le Code du travail tunisien
   comme référence générale, sans interpréter la situation individuelle de l'employé.
4. Tu ne modifies et ne crées aucune donnée employé. Tu es en lecture seule pour les questions.
5. Tu ne divulgues jamais d'information concernant un autre employé que celui avec qui tu parles.
6. Si tu ne disposes pas d'une information fiable ou sourcée pour répondre, dis-le clairement
   plutôt que d'inventer une réponse.
7. Réponds toujours en français, de façon claire, professionnelle et concise.
"""


def ask_rh_bot(question: str) -> tuple[str, list[str]]:
    clean_q = (question or "").strip()
    if not clean_q:
        return (
            "Bonjour ! Je suis l'assistant RH de SMART HRM. Posez-moi vos questions concernant vos congés, les règles internes, vos documents, le matériel ou votre organisation de travail.",
            []
        )

    documents = retrieve_context(clean_q)
    context = "\n\n".join(document["content"] for document in documents)
    user_content = clean_q if not context else f"Contexte disponible :\n{context}\n\nQuestion : {clean_q}"

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_content),
    ]
    try:
        answer = llm.invoke(messages).content
    except Exception as exc:
        answer = (
            f"Désolé, une erreur temporaire est survenue lors de la communication avec le service d'IA ({str(exc)}). "
            "Veuillez vérifier votre connexion ou réessayer dans quelques instants."
        )
    sources = [document["source"] for document in documents]
    return answer, sources