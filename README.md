# PapyGreek–LiGre: the PapyGreek Treebanks linked to the LiGre Lemma Bank

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24089052.svg)](https://doi.org/10.5281/zenodo.24089052)
[![Data: CC BY-SA 4.0](https://img.shields.io/badge/data-CC%20BY--SA%204.0-lightgrey.svg)](LICENSE-DATA.md)
[![Code: MIT](https://img.shields.io/badge/code-MIT-blue.svg)](LICENSE)

This repository contains the triples linking the [PapyGreek treebanks](https://github.com/papygreek/papygreek-treebanks) to the [LiGre Lemma Bank](https://github.com/ligre-lod/ligre_lemmabank) for Ancient Greek.

The PapyGreek treebanks consist of documentary papyri written in Postclassical Greek (ca. 300 BCE–700 CE), morphosyntactically annotated by the [Digital Grammar of Greek Documentary Papyri](https://papygreek.com/) project. Every word occurrence is published as a token and linked to its lemma in the LiGre Lemma Bank, following the model of the corpora in the [LiLa Knowledge Base](https://lila-erc.eu/) (for example [LASLA](https://github.com/CIRCSE/LASLA)).

## At a glance

| | |
|---|---|
| Corpus IRI | <https://w3id.org/ligre/data/corpora/PapyGreek/id/corpus> |
| Source | [PapyGreek Treebanks](https://github.com/papygreek/papygreek-treebanks) (Vierros et al.; the release pinned in `papygreek_to_ligre/settings.py`) |
| Data dump | [`ttl/complete_papygreek.ttl.gz`](ttl/complete_papygreek.ttl.gz) (Turtle, gzip) |
| VoID/DCAT description | [`ttl/PapyGreek_corpus.ttl`](ttl/PapyGreek_corpus.ttl); whole knowledge base: <https://ligre-lod.github.io/.well-known/void> |
| Linked to | [LiGre Lemma Bank](https://github.com/ligre-lod/ligre_lemmabank) (`lilaOntology:hasLemma`; the release pinned in `papygreek_to_ligre/settings.py`) |
| Vocabularies | POWLA, LiLa ontology and LiLa corpus ontology, Dublin Core, RDFS |
| Licence | Data [CC BY-SA 4.0](LICENSE-DATA.md); code [MIT](LICENSE) |
| Archived releases | Zenodo: <https://doi.org/10.5281/zenodo.24089052> (all versions), with a DOI per release (see [Releases and citation](#releases-and-citation)) |

The corpus is part of the LiGre Knowledge Base
(<https://w3id.org/ligre/data/id/KnowledgeBase>), together with the
LiGre Lemma Bank.

## Data model

Each papyrus is a `powla:Document` in the corpus. It has two citation structures (`lila_corpus:CitationStructure`):

- `CiteStructure`, dividing the text into parts (`Pars`) and lines (`Linea`). PapyGreek does not record sides or columns, so a new part starts wherever the line numbering restarts.
- `SentenceLayer`, dividing the text into sentences (`Sentence`).

Each word is a `powla:Terminal` with its form as written on the papyrus (`powla:hasStringValue`, PapyGreek's `orig_form`) and, where possible, a link to its lemma (`lilaOntology:hasLemma`). The lemma is PapyGreek's regularized lemma, so a misspelled form still links to its standard lemma.

The corpus IRI also describes the corpus as a dataset (`void:Dataset`, `dcat:Dataset`), with the VoID statistics of the release and a `void:Linkset` for the links to LiGre, counted on every run; [`05_dataset_description.rq`](queries/examples/05_dataset_description.rq) reads them.

IRIs are minted under the corpus IRI: a document is `…/corpus/{document id}`, its citation units are below it (`…/CiteStructure/Pars_1/Linea_3`, `…/SentenceLayer/Sentence_2`), and a token is `…/{document id}/{document id}_t_{position}`. The source is pinned to one PapyGreek release, so rebuilding gives the same IRIs; linking decisions change only the `lilaOntology:hasLemma` links.

## Linking

Every token goes through these steps; the pipeline logs how many tokens end up in each.

0. **Not a word.** Lost words, blank spaces, unresolved abbreviations and placeholders stay unlinked.
1. **Strict match.** The lemma and part of speech match exactly one LiGre lemma (for nouns, gender decides between several).
2. **Ambiguous match.** A part-of-speech clash or several candidates, decided by hand in `review/decisions_ambiguous.tsv`.
3. **Spelling variant.** The lemma matches a LiGre lemma only after normalisation, decided by hand in `review/decisions_wr_lv.tsv`.
4. **Missing from LiGre.** Mostly personal and place names and alphabetic numerals, listed in `review/list_unmatched.tsv`.

Decisions that change LiGre (a new lemma, spelling or part of speech) are exported as a correction file for the lemma
bank. How to fill in the decision files and submit the changes is explained in [`review/README.md`](review/README.md).

## Example queries

The queries in [`queries/examples/`](queries/examples) run on the data dump (and, for the written form of
the lemmas, on the LiGre Lemma Bank dump as well) in any SPARQL store, or with `scripts/run_query.py`,
which needs [pyoxigraph](https://pypi.org/project/pyoxigraph/) (`pip install pyoxigraph`):

```bash
python scripts/run_query.py queries/examples/01_documents_and_coverage.rq --data ttl/complete_papygreek.ttl.gz
python scripts/run_query.py queries/examples/02_most_frequent_lemmas.rq --data ttl/complete_papygreek.ttl.gz data/ligre_lemmabank.ttl
```

| Query | What it returns |
|---|---|
| [`01_documents_and_coverage.rq`](queries/examples/01_documents_and_coverage.rq) | Documents with their Trismegistos number, number of tokens and share of linked tokens. |
| [`02_most_frequent_lemmas.rq`](queries/examples/02_most_frequent_lemmas.rq) | The most frequent LiGre lemmas in the corpus. |
| [`03_occurrences_of_a_lemma.rq`](queries/examples/03_occurrences_of_a_lemma.rq) | Every occurrence of a lemma (ἀρτάβη) with its form, document and line. |
| [`04_unlinked_forms.rq`](queries/examples/04_unlinked_forms.rq) | The most frequent forms of unlinked tokens. |
| [`05_dataset_description.rq`](queries/examples/05_dataset_description.rq) | The VoID statistics of the corpus and of its links to LiGre. |

Two federated queries that combine the corpus with IGVLL and CLaSSES in the LiLa Knowledge Base are in the
[lemma bank](https://github.com/ligre-lod/ligre_lemmabank/tree/main/queries) (`07_loanword_coverage.rq` and
`08_shared_loanwords.rq`) and run on the [SPARQL page of LiGre](https://ligre-lod.github.io/sparql/).

## Known limitations

- Not every token has a lemma link: lemmas missing from LiGre (see *Linking*, step 4), undecided matches,
  and words waiting for a lemma LiGre will add. Unlinked tokens stay in the corpus.
- Homographs share one LiGre lemma: PapyGreek numbers them (`λέγω1`, `λέγω2`), but LiGre has one lemma per
  spelling, part of speech and gender.
- Token strings are PapyGreek's original forms, including editorial signs (`(ἀρταβῶν)`, `<ἀρτάβας>`).
- Elliptic tokens, the syntactic annotation and the morphological tags of PapyGreek are not (yet) published.
- The corpus is published as a data dump. Its IRIs resolve to a page of the
  [LiGre website](https://ligre-lod.github.io/ligre_lemmabank/) in a browser, and to a Turtle file for other clients.

## Repository layout

- `papygreek_to_ligre/`: the pipeline (`sources/` downloads and reads the data, `linking/` links the lemmas, `rdf/` writes the Turtle; `settings.py` pins the sources)
- `ttl/`: the corpus description and the complete corpus (`ttl/texts/`, one file per papyrus, is written by the pipeline but not committed)
- `review/`: the decision files and the manual check (see [`review/README.md`](review/README.md))
- `queries/examples/`: the example queries
- `scripts/`: `release.py` (see [RELEASING.md](RELEASING.md)), `run_query.py`, `list_unmatched.py` and `export_ligre_corrections.py`

## Local setup

```bash
pip install -r requirements.txt
python -m papygreek_to_ligre
```

Run it from the repository root. The pipeline downloads the PapyGreek Treebanks and the LiGre Lemma Bank into
`data/`, in the versions pinned in `papygreek_to_ligre/settings.py`, writes the Turtle files into `ttl/` and
updates the decision files in `review/`. Options: `--base-iri`, `--output-dir`, `--data-dir`, `--review-dir`,
`--refresh`, `--skip-complete-file`.

## Releases and citation

Releases follow [semantic versioning](https://semver.org/) (`vMAJOR.MINOR.PATCH`); changes are listed in
[CHANGELOG.md](CHANGELOG.md) and the procedure is in [RELEASING.md](RELEASING.md). Each release is archived on
Zenodo. Cite the corpus with its Zenodo DOI: the concept DOI resolves to the latest release, and each release has
its own DOI on the Zenodo record. [CITATION.cff](CITATION.cff) also gives the PapyGreek Treebanks release the
corpus is derived from: please cite it as well.

## Sustainability

PapyGreek–LiGre is maintained by Paulien Lemay (Ghent Centre for Digital Humanities, Ghent University) at least
until 2030, the expected end of the maintainer's PhD; who maintains it after that is not yet decided. It stays
available without a maintainer: the corpus is part of the static files of the LiGre website (see *Sustainability* in
the [lemma bank](https://github.com/ligre-lod/ligre_lemmabank#sustainability)), which need no server, the IRIs use
the [w3id.org](https://w3id.org/) persistent namespace, and every release is archived on Zenodo. Issues can be
reported through the [GitHub issue tracker](https://github.com/ligre-lod/papygreek/issues).

## Source and licence

The treebanks are created by the PapyGreek project and licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The project received funding from the European Research Council (ERC) under the European Union's Horizon 2020 research and innovation programme (grant agreement No 758481).

The data (the RDF in `ttl/` and the decisions in `review/`) is derived from the PapyGreek Treebanks and is licensed
under [CC BY-SA 4.0](LICENSE-DATA.md); the code under the [MIT License](LICENSE).
