
from citation_verifier import verify_citations


verified_sources = [
    {
        "index": 1,
        "title": "Multisensory Artificial Intelligence",
        "url": "https://arxiv.org/abs/2404.18976"
    },
    {
        "index": 2,
        "title": "Research Paper Two",
        "url": "https://doi.org/10.1038/example"
    }
]


# TEST 1: Correct citation and URL
report_1 = """
Multimodal AI combines different data modalities [1].

## References

* [1] Multisensory Artificial Intelligence -
https://arxiv.org/abs/2404.18976
"""

print("\nTEST 1: CORRECT URL")
print(verify_citations(report_1, verified_sources))


# TEST 2: Incorrect URL
report_2 = """
Multimodal AI combines different data modalities [1].

## References

* [1] Multisensory Artificial Intelligence -
https://arxiv.org/abs/9999.99999
"""

print("\nTEST 2: INCORRECT URL")
print(verify_citations(report_2, verified_sources))


# TEST 3: Missing reference
report_3 = """
Multimodal AI combines different data modalities [2].

## References

* [1] Multisensory Artificial Intelligence -
https://arxiv.org/abs/2404.18976
"""

print("\nTEST 3: MISSING REFERENCE")
print(verify_citations(report_3, verified_sources))

# TEST 4: Actual Gemini report format

report_4 = """
## 1. Introduction

Multimodal AI combines different data modalities [1].

## 7. References

1. **Foundations of Multisensory Artificial Intelligence**
   Authors: Research Paper Authors (2024)
   URL: https://arxiv.org/html/2404.18976
   ArXiv ID: `2404.18976v1`
"""

gemini_verified_sources = [
    {
        "index": 1,
        "title": "Foundations of Multisensory Artificial Intelligence",
        "url": "https://arxiv.org/html/2404.18976"
    }
]

print("\nTEST 4: ACTUAL GEMINI REPORT FORMAT")
print(verify_citations(report_4, gemini_verified_sources))
