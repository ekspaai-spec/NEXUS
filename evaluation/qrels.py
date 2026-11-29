from dataclasses import dataclass, field

from nexus.search.tokenizer import normalize_text

from evaluation.queries import EvalQuery


@dataclass
class Qrels:
    relevant: dict[str, set[tuple[str, int]]]
    corpus_size: int = 0


def build_qrels(
    queries: list[EvalQuery],
    chunks: list[tuple[str, int, str]],
) -> Qrels:
    relevant: dict[str, set[tuple[str, int]]] = {}
    for query in queries:
        phrase = normalize_text(query.expected_phrase)
        matches = {
            (title, seq)
            for title, seq, text in chunks
            if title == query.expected_title and phrase in normalize_text(text)
        }
        relevant[query.text] = matches
    return Qrels(relevant=relevant, corpus_size=len(chunks))
