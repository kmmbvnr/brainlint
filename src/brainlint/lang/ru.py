from brainlint.lang.base import LanguageProfile

RUSSIAN = LanguageProfile(
    code="ru",
    name="Russian",
    no_split_abbreviations=(
        "т. е.",
        "т. к.",
        "т. н.",
        "т. ч.",
        "т. о.",
        "напр.",
        "см.",
        "ср.",
        "рис.",
        "табл.",
        "стр.",
        "гл.",
        "им.",
        "проф.",
        "акад.",
        "англ.",
        "лат.",
        "нем.",
        "франц.",
    ),
)
