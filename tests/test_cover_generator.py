from src.renderer.cover_generator import CoverGenerator


def test_cover_topic_prioritizes_paper_theme():
    generator = CoverGenerator()

    topic = generator.infer_topic(
        "OpenDeepThink: Parallel Reasoning via Bradley--Terry Aggregation",
        "We study reasoning models with test-time search and verifiers.",
        ["cs.LG"],
    )

    assert topic == "大模型推理"


def test_cover_wraps_long_titles_into_multiple_lines():
    generator = CoverGenerator()

    lines = generator._wrap_text(
        "A Very Long Research Paper Title About Reasoning Models and Parallel Aggregation",
        max_chars=24,
        max_lines=3,
    )

    assert 1 < len(lines) <= 3
    assert all(len(line) <= 27 for line in lines)


def test_cover_stem_is_unique_per_title():
    generator = CoverGenerator()

    left = generator._cover_stem("Paper A")
    right = generator._cover_stem("Paper B")

    assert left != right
    assert left.startswith("paper-a-")
