# Reviewing the links to LiGre

This folder holds the manual review of the links from the PapyGreek lemmas to the LiGre Lemma Bank. Run the
commands below from the root of the repository.

| File | Content |
|---|---|
| `decisions_ambiguous.tsv` | ambiguous matches, decided by hand (step 2) |
| `decisions_wr_lv.tsv` | spelling variants, decided by hand (step 3) |
| `list_unmatched.tsv` | every other unlinked lemma, written by `scripts/list_unmatched.py` (see *Unmatched lemmas*) |
| `manual_check.tsv` | the manual check of a random sample of 100 automatic links (PapyGreek lemma and part of speech to LiGre lemma, 764 tokens) against their context in the papyri, with its judgement and the date |

## Linking steps

Every token goes through these steps; the pipeline logs how many tokens end up in each. The pipeline writes only the two decision files in `review/`, `decisions_ambiguous.tsv` and `decisions_wr_lv.tsv`. Every run adds the cases that are still open, keeps everything you filled in, and drops undecided rows that are no longer open; undecided rows come first. The columns after the decision columns are information the pipeline fills in. A row you have not filled in is ignored; a row that is filled in but incomplete or wrong is skipped with a warning (the pipeline and the export name the row and what is missing), so you can decide part of the file and run again.

0. **Not a word.** Tokens that PapyGreek marks in the lemma field as no identifiable word are left unlinked: a lost or partly lost word (`|gap:…|` or `G` in the lemma, the placeholder lemma `γ` on an untagged token), a blank space (`|vac:…|`), an unresolved abbreviation (lemma ending in `…`) or a placeholder (`TO_ADD`, a part-of-speech tag in the lemma field). Each token is counted under the marker that excluded it. The rules are in `linking/not_a_word.py`.
1. **Strict match.** The PapyGreek lemma and part of speech match exactly one LiGre lemma. PapyGreek's AGDT tags are compared to LiGre's Universal Dependencies tags through `STRICT_UNIVERSAL_TAGS_BY_PAPYGREEK_POS` in `linking/pos_tags.py`. When a noun matches several LiGre lemmas, its gender picks the one with the same gender (LiGre has a masculine and a feminine λίψ). PapyGreek numbers homographs (`λέγω1`, `λέγω2`); LiGre does not distinguish them (it has one lemma per spelling, part of speech and gender), so a numbered lemma whose spelling matches only one LiGre lemma is a strict match too. To link it elsewhere, add a row for the numbered lemma to `decisions_ambiguous.tsv` (εὐθύς2, always εὐθέως, to LiGre's adverb εὐθέως).
2. **Ambiguous matches** (`decisions_ambiguous.tsv`). The lemma is in LiGre, but the match does not say which LiGre lemma the tokens belong to. Two kinds of matches end up here, each with its `status`:
   - **Part-of-speech clash** (`undecided`): LiGre has the spelling, but only with another part of speech (PapyGreek's adverb καλός, LiGre's adjective καλός). When the LiGre candidates have several parts of speech, `ligre_pos` lists them (`ADJ/NOUN`): keep the one you decide on.
   - **Several LiGre lemmas** (`ambiguous`): the spelling and part of speech match more than one LiGre lemma, and gender cannot tell them apart (θεῖος1: two nouns θεῖος).

   The tokens stay unlinked until the row is decided. Every row also shows its `tokens` and its LiGre `candidates` (part of speech and id), the most frequent first.

   **How to decide.** Fill in `decision`, `ligre_lemma` and, if LiGre has to change, the LiGre change columns (see *Submitting the changes to LiGre*) (an empty `ligre_change` means `none`). Every decision links its tokens to a LiGre lemma; `decision` says why: `convention` (both tags are defensible), `ligre-pos-wrong`, `papygreek-pos-wrong`, `same-word` (PapyGreek's numbered homograph is LiGre's word), `papygreek-lemma-differs` (PapyGreek files the word under another lemma, such as an -ως adverb under its adjective), `papygreek-lemma-wrong`, `ligre-lemma-missing` (LiGre will add the lemma), `ligre-spelling-missing` (LiGre will add PapyGreek's spelling as a written representation of a lemma it has) or `crasis` (one token, several words). The tokens link to the LiGre lemma in `ligre_lemma`, or, if it is empty, to the lemma LiGre will add (`ligre_change` `add`) or the lemma that gets the spelling (`add-wr`), or else to the LiGre lemma with PapyGreek's spelling. A crasis gives several ids in `ligre_lemma`, separated by a space (κοὐκ: καί and οὐ), and its token gets a link to each. A lemma with a homograph number (`λίψ1`) applies to that homograph only, one without (`λίψ`) to all of them.
3. **Spelling variants** (`decisions_wr_lv.tsv`). The lemma is not in LiGre as it is spelled, but matches a LiGre lemma once its spelling is normalised. The row is then a PapyGreek spelling error, a spelling LiGre lacks (a written representation, WR), another inflected form of the same word that PapyGreek uses as lemma (a lemma variant, LV), an error in LiGre, or a different word. WR and LV follow Swaelens, Mambrini & Passarotti (2026): a WR differs only in spelling and leaves the inflection unchanged (θάλασσα, θάλαττα); an LV is another inflected form of the same word that can serve as lemma (γράφω, γράφομαι). The tokens stay unlinked until the row is decided.

   The pipeline tries these rules, in this order, and records the first that matches in `rule` (`linking/variants.py`; numerals are left out):

   | `rule` | Example |
   |---|---|
   | accents, breathings or editorial signs (diaeresis, dots under letters) | πρόσδιατρίβω, προσδιατρίβω |
   | iota subscript | χρήζω, χρῄζω |
   | capitalisation | Φίλων, φίλων |
   | spelling: σσ/ττ, ρσ/ρρ, γιν/γιγν, μιγ/μειγ, συν/ξυν | ἀπαλλάττω, ἀπαλλάσσω |
   | voice, for verbs: -ομαι/-ω, -ουμαι/-εω, -αω, -οω | ἀσφαλίζομαι, ἀσφαλίζω |

   Besides the `rule`, it fills in `papygreek_pos`, `tokens`, `candidates` (every matching LiGre lemma with its spelling, part of speech and id), and `lsj_papygreek` and `lsj_ligre`, the addresses of both spellings on [lsj.gr](https://lsj.gr) to check them (whether a page exists is for you to see).

   **How to decide.** The first six columns are yours:

   | Column | Content |
   |---|---|
   | `lemma` | PapyGreek's lemma |
   | `ligre_lemma` | the id of the LiGre lemma the decision is about; prefilled when there is one clear candidate |
   | `decision` | empty (not decided yet) or one of the values below |
   | `new_pos`, `new_gender` | for `new`: the part of speech (`PROPN` for a name) and, for `NOUN`, the gender (`m`, `f`, `n`), which a `PROPN` may leave empty when it has none (an indeclinable name such as an Egyptian month); for `lv` and `correct-ligre` only to deviate from the LiGre lemma's |
   | `note` | your note, e.g. the LSJ entry you checked |

   | `decision` | Meaning | What happens |
   |---|---|---|
   | `link` | PapyGreek's spelling is an error (πρόσδιατρίβω) | the tokens link to `ligre_lemma` |
   | `wr` | PapyGreek's spelling is a WR of `ligre_lemma` (ἀπαλλάττω, ἀπαλλάσσω) | LiGre gets the spelling (`add-wr`); the tokens link to `ligre_lemma` |
   | `lv` | PapyGreek's lemma is an LV of `ligre_lemma` (ἀσφαλίζομαι, ἀσφαλίζω) | LiGre gets PapyGreek's lemma as a new lemma, a lemma variant of `ligre_lemma` (`add` and `add-variant`); the tokens link to it once LiGre has it |
   | `correct-ligre` | LiGre's spelling is wrong, PapyGreek's is right | LiGre corrects the spelling of `ligre_lemma` (`correct`); the tokens link to it |
   | `new` | a different word that LiGre lacks, e.g. a name that only matches a common word (Φίλων, φίλων) | LiGre gets PapyGreek's lemma as a new lemma with `new_pos` and `new_gender` (`add`); leave `ligre_lemma` empty |

4. **Lemmas missing from LiGre.** The lemma does not match any LiGre lemma, not even after normalisation: mostly personal and place names and alphabetic numerals. Its tokens stay in the corpus without a lemma and are not in either decision file, but they are listed in `review/list_unmatched.tsv` (see *Unmatched lemmas*); they link once LiGre has the lemma. To get a lemma into LiGre, add it there with a correction.

A lemma can be decided in only one of the two decision files.

## Unmatched lemmas

`scripts/list_unmatched.py` lists every unlinked lemma that is in neither decision file in
`review/list_unmatched.tsv`, so that the gaps can be inspected without running the pipeline:

```bash
uv run python scripts/list_unmatched.py
```

It links the tokens exactly as the pipeline does (with the decisions in `review/` and the data in `data/`), and
writes one row per PapyGreek lemma and part of speech whose tokens are not linked, except the lemmas listed in
`decisions_ambiguous.tsv` or `decisions_wr_lv.tsv`. Together, the three files account for every unlinked token.
Run it after the pipeline, so that the decision files are up to date. The file is a list, not a decision file:
the pipeline does not read it, and every run overwrites it.

| Column | Content |
|---|---|
| `lemma`, `papygreek_pos` | PapyGreek's lemma and part of speech |
| `reason` | `not in LiGre` (step 4), or `not a word: <rule>` for a token set aside in step 0, with the rule that set it aside |
| `tokens`, `documents` | the number of unlinked tokens and of papyri they occur in |
| `forms` | the forms as written on the papyri, the most frequent first (at most ten) |
| `examples` | up to three occurrences, as document and line |
| `lsj_papygreek` | for `not in LiGre`, the address of the lemma on [lsj.gr](https://lsj.gr) |

Rows are sorted by reason (`not in LiGre` first) and then by number of tokens.

## Submitting the changes to LiGre

The two decision files are the only place where the review records changes to LiGre. In
`decisions_ambiguous.tsv` they are in the LiGre change columns; in `decisions_wr_lv.tsv` the `decision`
stands for them (see the table above).

| `ligre_change` | LiGre gets | Columns |
|---|---|---|
| `none` or empty | no change | – |
| `correct` | a new part of speech, gender or spelling for lemma `ligre_id` (same id and IRI) | `ligre_id`, `ligre_new_pos`, `ligre_new_gender` (`NOUN`, `PROPN`), optionally `ligre_new_lemma` |
| `add` | a new lemma; with `ligre_variant_of`, a lemma variant of that LiGre lemma | `ligre_new_lemma`, `ligre_new_pos`, `ligre_new_gender` (`NOUN`, `PROPN`), optionally `ligre_variant_of` |
| `add-wr` | the spelling `ligre_new_lemma` as an extra written representation of lemma `ligre_id` (decision `ligre-spelling-missing`) | `ligre_id`, `ligre_new_lemma` |

Rows about the same LiGre lemma must give the same change; two lemmas corrected to the same lemma are
merged. Once a LiGre release contains a change, the tokens link without a decision; the export leaves out the
changes the pinned LiGre release already has, so the decision files can stay as they are.

`scripts/export_ligre_corrections.py` writes the complete rows of both files as
`ligre_corrections/papygreek-review.tsv`, in the format of the lemma bank's `data/corrections/` (see its
`data/corrections/README.md`). Copy it into a branch of the lemma bank and run its check:

```bash
uv run python scripts/export_ligre_corrections.py
cp ligre_corrections/papygreek-review.tsv ../ligre_lemmabank/data/corrections/YYYY-MM-DD_papygreek-review.tsv
cd ../ligre_lemmabank && uv run --with-requirements requirements.txt python scripts/check.py
```
