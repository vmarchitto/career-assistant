from types import SimpleNamespace
from unittest.mock import patch

from llm_handler import EmployerAnalysis, EmployerRecommendations, generate_recommendations

COMPANIES = [{"company_name": "Example Robotics", "industry": "Manufacturing"}]


def response(name, highlights=()):
    return SimpleNamespace(output_parsed=EmployerRecommendations(recommendations=[
        EmployerAnalysis(
            company_name=name, fit_level="possible", fit_reasons=["Related field"],
            skill_gaps=[], recruiter_questions=["What do interns do?", "What tools do teams use?"],
            intro="I'm a Mines mechanical engineering student who built a robot arm.",
            skills_to_highlight=list(highlights),
        )
    ]))


def run(responses):
    with (
        patch("llm_handler.CareerAssistantRetriever.search_companies", return_value=COMPANIES),
        patch("llm_handler.client.responses.parse", side_effect=responses) as mock_api,
        patch("llm_handler.save_usage"),
    ):
        try:
            result = generate_recommendations(
                "Mechanical Engineering", ["Python", "SolidWorks"], ["Robotics"], limit=1
            )
        except ValueError as error:
            result = error
    return result, mock_api.call_count


# An invented employer is retried once, then the valid answer is used
result, calls = run([response("FakeCorp"), response("Example Robotics")])
assert calls == 2 and result.recommendations[0].company_name == "Example Robotics", (calls, result)
print("PASS: Invalid output retried once")

# Two invalid answers in a row still fail safely
result, calls = run([response("FakeCorp"), response("FakeCorp")])
assert calls == 2 and isinstance(result, ValueError), (calls, result)
print("PASS: Repeated invalid output rejected")

# Only skills the student listed can be highlighted
result, calls = run([response("Example Robotics", ["python", "Kubernetes", "SolidWorks"])])
assert calls == 1
assert result.recommendations[0].skills_to_highlight == ["python", "SolidWorks"], result
assert result.recommendations[0].intro
print("PASS: Highlighted skills limited to the student's own")

# No fair employers for this major: clear message, no API call
with (
    patch("llm_handler.CareerAssistantRetriever.search_companies", return_value=[]),
    patch("llm_handler.client.responses.parse") as mock_api,
):
    try:
        generate_recommendations("Biology", [], [], limit=3, only_companies=set())
        raise AssertionError("Expected ValueError")
    except ValueError as error:
        assert "career fair" in str(error), error
    mock_api.assert_not_called()
print("PASS: Fair-only with no matches explains how to see all employers")
