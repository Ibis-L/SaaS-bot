from pydantic import BaseModel, Field

class IntentClassification(BaseModel):
    """
    Classifies the user's intent.
    Examples:
    - User: "Hi there!" -> intent: "greeting"
    - User: "How much does the Pro plan cost?" -> intent: "product_inquiry"
    - User: "I want to sign up for the Pro plan for my YouTube channel" -> intent: "high_intent"
    """
    intent: str = Field(
        description=(
            "The intent of the user. Choose exactly one of the following: "
            "'greeting', 'product_inquiry', 'high_intent'."
        ),
        enum=["greeting", "product_inquiry", "high_intent"]
    )
