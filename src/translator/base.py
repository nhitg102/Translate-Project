"""Giao diện chung cho tất cả dịch vụ dịch thuật.

Protocol giúp kiểm tra kiểu ở IDE, không tạo thêm network request.
"""
from typing import Protocol


class Translator(Protocol):
    def translate(
        self,
        text: str,
        source_language: str,
        target_language: str,
    ) -> str:
        ...
