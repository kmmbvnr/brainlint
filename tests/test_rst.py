import json

import pytest

from brainlint import cli
from brainlint.sources import expand_paths, make_source
from brainlint.splitter import split_source


@pytest.mark.parametrize(
    ("title", "label", "question"),
    [("Check", "switch", "Why now?"), ("Проверка", "ключ", "Почему сейчас?")],
)
def test_rst_prose_and_locations(tmp_path, capsys, title, label, question):
    body = f"""{title}
=========

.. autoclass:: internal.Hidden
   :members:

.. code-block:: python
   :linenos:

   print('hidden')

.. note:: :ref:`{label} <target>` uses ``value``.

.. list-table::
   :header-rows: 0

   * - First.
     - Second.

Plain paragraph.

.. seealso::

   *{question}*
"""
    path = tmp_path / "guide.rst"
    path.write_text(body)
    (tmp_path / "notes.md").touch()
    assert expand_paths([str(tmp_path)]) == [str(path), str(tmp_path / "notes.md")]
    source = make_source(str(path), body, "rst")
    sections, sentences = split_source(source)
    assert sections[-1].title == title
    visible = [s.text for s in sentences]
    assert visible == [f"{label} uses value.", "First.", "Second.", "Plain paragraph.", question]
    assert [body[a:b].strip() for a, b in source.code_blocks] == ["print('hidden')"]
    fixture = tmp_path / "responses.json"
    fixture.write_text(
        json.dumps(
            {
                "extractions": [
                    {
                        "text": text,
                        "extraction": {"role": "claim"}
                        if text != question
                        else {
                            "role": "open_question",
                            "questions_opened": [{"id": "q", "text": question}],
                        },
                    }
                    for text in visible
                ]
            }
        )
    )
    cfg = tmp_path / "brainlint.yaml"
    cfg.write_text("rules:\n  QUD002:\n    enabled: true\n", encoding="utf-8")
    args = [
        "check",
        str(path),
        "--config",
        str(cfg),
        "--backend",
        "replay",
        "--fixtures",
        str(fixture),
    ]
    assert cli.main([*args, "--format", "json"]) == 1
    result = json.loads(capsys.readouterr().out)
    gap = next(d for d in result["diagnostics"] if d["rule_id"] == "QUD002")
    start = body.index(question)
    assert (gap["path"], gap["start"], gap["line"], gap["column"]) == (
        str(path),
        start,
        body.count("\n", 0, start) + 1,
        5,
    )
    for flag in ("--explain", "--reader-summary"):
        assert cli.main([*args, flag]) == 1
        assert question in capsys.readouterr().out
