"""Check the model's citations against the chunks it was given."""

import re


def check_citations(answer: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    """Remove citations to sources that don't exist, and list the ones that do."""
    cited = {int(number) for number in re.findall(r"\[(\d+)\]", answer)}
    valid = {number for number in cited if 1 <= number <= len(chunks)}

    for number in cited - valid:
        answer = answer.replace(f"[{number}]", "")

    sources = [
        {
            "number": number,
            "document": chunks[number - 1]["document"],
            "text": chunks[number - 1]["text"],
        }
        for number in sorted(valid)
    ]
    return answer.strip(), sources
