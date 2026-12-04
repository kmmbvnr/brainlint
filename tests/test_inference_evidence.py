import pytest

from brainlint.backends import ExtractionContext
from brainlint.models import Extraction, Prerequisite, Sentence
from brainlint.pipeline import _supported_premise


@pytest.mark.parametrize("role", ["transition", "claim"])
def test_missing_dependency_requires_grounded_target_and_given(role):
    text = "With the fuse open, the lamp stays dark."
    sentence = Sentence(id="s2", text=text, span=(0, len(text)), section=0)
    context = ExtractionContext(language="en", read_so_far=(), known_concepts=(), open_questions=())
    extraction = Extraction(role=role)
    premise = Prerequisite(
        concept="circuit",
        proposition="The lamp draws power only through the fuse.",
        stated_in_text=False,
        target="the lamp stays dark",
        given="the fuse open",
    )
    assert _supported_premise(premise, sentence, extraction, context)
    for field, value in (("given", ""), ("target", "the switch opened"), ("given", premise.target)):
        assert not _supported_premise(
            premise.model_copy(update={field: value}), sentence, extraction, context
        )
