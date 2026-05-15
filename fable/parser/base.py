from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List

from fable.ir.schema import Program


@dataclass(frozen=True)
class ParseResult:
    ir: Program
    logs: List[str]
    warnings: List[str]


class Parser(ABC):
    @abstractmethod
    def parse(self, source: str) -> ParseResult:
        raise NotImplementedError
