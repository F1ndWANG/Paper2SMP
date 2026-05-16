class SensitiveChecker:
    risky_terms = [
        "保证收益",
        "医疗诊断",
        "疾病诊断",
        "治疗方案",
        "治愈",
        "绝对领先",
        "100%",
        "一定正确",
        "彻底解决",
        "完全消除",
        "吊打",
        "已被顶会接收",
    ]

    def has_risk(self, text: str) -> bool:
        return bool(self.matches(text))

    def matches(self, text: str) -> list[str]:
        return [term for term in self.risky_terms if term in text]
