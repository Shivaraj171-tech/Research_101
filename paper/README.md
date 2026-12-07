# Paper skeleton (LaTeX)

`main.tex` holds the four results with corrected statements and proofs (see docs/11), related work wired to `refs.bib`, and `\todo{}` markers for what is still missing. Every BibTeX field is either verified or carries a `note = {... verify}`.

```bash
cd paper && latexmk -pdf main.tex     # or: pdflatex main && bibtex main && pdflatex main && pdflatex main
```
