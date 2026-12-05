
from unittest.mock import patch
from llm_handler import generate_recommendations

with (
    patch(
        "llm_handler.CareerAssistantRetriever.search_companies",
        return_value=[]
    ),
    patch("llm_handler.client.responses.parse") as mock_api
):
    try:
        generate_recommendations(
            student_major="Banana Wizardry",
            skills=["Python"],
            interests=["Research"],
            limit=3
        )

        raise AssertionError(
            "Unsupported major was not rejected."
        )

    except ValueError as error:
        assert "No employers found" in str(error)

    mock_api.assert_not_called()

print("PASS: Unsupported major rejected")
print("PASS: No OpenAI API call made")
