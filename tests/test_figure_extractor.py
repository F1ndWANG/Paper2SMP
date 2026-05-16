from src.parser.figure_extractor import FigureExtractor


class FakeRect:
    def __init__(self, x0, y0, x1, y1):
        self.x0 = x0
        self.y0 = y0
        self.x1 = x1
        self.y1 = y1

    @property
    def width(self):
        return self.x1 - self.x0

    @property
    def height(self):
        return self.y1 - self.y0

    def __or__(self, other):
        return FakeRect(
            min(self.x0, other.x0),
            min(self.y0, other.y0),
            max(self.x1, other.x1),
            max(self.y1, other.y1),
        )


class FakePage:
    rect = FakeRect(0, 0, 600, 800)

    def search_for(self, _text):
        return [FakeRect(120, 620, 250, 640)]

    def get_text(self, _kind):
        if _kind == "dict":
            return {
                "blocks": [
                    {"type": 0, "bbox": (40, 100, 250, 500)},
                    {"type": 1, "bbox": (320, 280, 560, 560)},
                ]
            }
        if _kind == "blocks":
            return [(120, 620, 250, 640, "Figure 1: Architecture overview", 0, 0)]
        raise AssertionError(_kind)

    def get_drawings(self):
        return []


class FakeVectorPage(FakePage):
    def get_text(self, _kind):
        if _kind == "dict":
            return {"blocks": []}
        if _kind == "blocks":
            return [(120, 620, 250, 640, "Figure 1: Architecture overview", 0, 0)]
        raise AssertionError(_kind)

    def get_drawings(self):
        return [
            {"rect": FakeRect(320, 280, 430, 400)},
            {"rect": FakeRect(425, 300, 560, 420)},
        ]


def test_figure_clip_prefers_embedded_image_region():
    clip = FigureExtractor()._figure_clip(FakePage(), "Figure 1: Architecture overview")

    assert clip.x0 > 300
    assert clip.x1 <= 600
    assert clip.y0 < 280
    assert clip.y1 > 560


def test_figure_clip_uses_vector_drawing_region_when_no_image_block_exists():
    clip = FigureExtractor()._figure_clip(FakeVectorPage(), "Figure 1: Architecture overview")

    assert clip.x0 > 300
    assert clip.x1 <= 600
    assert clip.y0 < 280
    assert clip.y1 > 420


class FakeGroupedPage(FakePage):
    def search_for(self, _text):
        return [FakeRect(50, 300, 100, 320)]

    def get_text(self, _kind):
        if _kind == "dict":
            return {
                "blocks": [
                    {"type": 1, "bbox": (50, 100, 220, 260)},
                    {"type": 0, "bbox": (240, 105, 555, 155)},
                    {"type": 0, "bbox": (240, 160, 555, 260)},
                ]
            }
        if _kind == "blocks":
            return [(50, 300, 555, 325, "Figure 1: grouped caption", 0, 0)]
        raise AssertionError(_kind)


def test_figure_clip_groups_multi_block_figure_with_caption():
    clip = FigureExtractor()._figure_clip(FakeGroupedPage(), "Figure 1: grouped caption")

    assert clip.x0 <= 50
    assert clip.x1 >= 555
    assert clip.y0 < 100
    assert clip.y1 > 325


def test_caption_search_terms_support_collapsed_figure_label():
    terms = FigureExtractor()._caption_search_terms("Figure1")

    assert terms == ["Figure1", "Figure 1"]


def test_architecture_caption_scores_above_chart_caption():
    extractor = FigureExtractor()

    architecture_score = extractor._score_text("Figure 2: Transformer-MoE architecture and MoE block overview.")
    chart_score = extractor._score_text("Figure 5: Robust LR transfer with validation loss and training accuracy.")

    assert architecture_score > chart_score
