# Persian exam book production

[راهنمای کامل فارسی](README.fa.md)

```mermaid
flowchart LR
A[Source DOCX] --> B{Recognized chapter structure?}
B -->|No| C[Stop for editorial review]
B -->|Yes| D[Group questions and answers] --> E[Apply publisher layout] --> F[Review Word and PDF output]
```

The editor supplies the text. The application separates questions from explanations and applies the publisher’s typography and pagination rules. The editor retains control over the content.

### Follow one question through production

| Source document | Typeset question | Answer section |
|---|---|---|
| ![Original question and answer](samples/before.png) | ![Question and four choices](samples/question.png) | ![Formatted explanation](samples/answer.png) |

### Verification boundary

The [chapter arranger](outputs/Pardazesh/arrange.py) moved a synthetic four-choice question’s explanation into a separate answer section and rejected a three-choice variant. These checks cover document structure. Final line breaks, font substitution and page boundaries still require visual review in Word and the exported PDF. See the [chapter export code](outputs/Pardazesh/export_chapter.py).

[Reviewed source revision ad35226](https://github.com/matinkafashian/pardazesh-book-layout/tree/ad3522644d03e705d19ba777003113555806c8b2)
