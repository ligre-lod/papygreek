import argparse
import csv
import sys
from pathlib import Path

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import DCTERMS, OWL, RDFS

REPOSITORY_DIRECTORY = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPOSITORY_DIRECTORY))

from papygreek_to_ligre import settings
from papygreek_to_ligre.linking.lemma_bank import LemmaBank, lemma_rows_from_graph
from papygreek_to_ligre.linking.pos_decisions import LigreChangeKind, complete_decision_rows, decision_rows
from papygreek_to_ligre.linking.pos_tags import (AGDT_TAG_BY_LILA_GENDER, GENDERED_TAGS,
                                                 UNIVERSAL_TAG_BY_LILA_PART_OF_SPEECH)
from papygreek_to_ligre.rdf.namespaces import LILA, ONTOLEX

COLUMNS = ["action", "ligre_id", "lemma", "pos", "gender", "new_lemma", "new_pos", "new_gender", "replaced_by",
           "reason", "evidence", "submitted_by"]
REVIEW_DIRECTORY = REPOSITORY_DIRECTORY / settings.DEFAULT_REVIEW_DIRECTORY
LEMMA_BANK = REPOSITORY_DIRECTORY / settings.DEFAULT_DATA_DIRECTORY / settings.LEMMA_BANK_FILENAME
ACTION_ORDER = ("correct", "merge", "add", "add-wr", "add-variant")
OUTPUT = REPOSITORY_DIRECTORY / "ligre_corrections" / "papygreek-review.tsv"
LEMMA_IRI = "https://w3id.org/ligre/data/id/lemma/"


def read_arguments():
    parser = argparse.ArgumentParser(description="Write the LiGre changes in the decision files in review/ as a LiGre "
                                                 "corrections file.")
    parser.add_argument("--review-dir", type=Path, default=REVIEW_DIRECTORY)
    parser.add_argument("--lemma-bank", type=Path, default=LEMMA_BANK, help="the LiGre dump the decisions refer to")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--submitted-by", default=settings.CORPUS_CREATORS[0]["iri"])
    return parser.parse_args()


class LigreState:
    def __init__(self, graph):
        self.graph = graph
        self.ids_by_written_form = {}
        for iri in graph.subjects(RDFS.label, None):
            lemma_id = self.id_of(iri)
            if lemma_id and self.analysis(lemma_id):
                for written_form in graph.objects(iri, ONTOLEX.writtenRep):
                    self.ids_by_written_form.setdefault(str(written_form), set()).add(lemma_id)

    @staticmethod
    def id_of(iri):
        return str(iri)[len(LEMMA_IRI):] if str(iri).startswith(LEMMA_IRI) else None

    @staticmethod
    def iri(lemma_id):
        return URIRef(LEMMA_IRI + lemma_id)

    def analysis(self, lemma_id):
        iri = self.iri(lemma_id)
        label = self.graph.value(iri, RDFS.label)
        if label is None or (iri, OWL.deprecated, Literal(True)) in self.graph:
            return None
        tags = [UNIVERSAL_TAG_BY_LILA_PART_OF_SPEECH.get(pos) for pos in self.graph.objects(iri, LILA.hasPOS)]
        genders = [AGDT_TAG_BY_LILA_GENDER.get(gender) for gender in self.graph.objects(iri, LILA.hasGender)]
        if len(tags) != 1 or len(genders) > 1:
            return None
        return str(label), tags[0], genders[0] if genders and tags[0] in GENDERED_TAGS else ""

    def lemma_with(self, lemma, pos, gender):
        for lemma_id in sorted(self.ids_by_written_form.get(lemma, ()), key=int):
            analysis = self.analysis(lemma_id)
            if analysis and analysis[1:] == (pos, gender or ""):
                return lemma_id
        return None

    def is_replaced(self, lemma_id):
        return self.graph.value(self.iri(lemma_id), DCTERMS.isReplacedBy) is not None

    def has_written_form(self, lemma_id, written_form):
        return (self.iri(lemma_id), ONTOLEX.writtenRep, Literal(written_form, lang="grc")) in self.graph

    def are_variants(self, lemma_id, other_id):
        return (self.iri(lemma_id), LILA.lemmaVariant, self.iri(other_id)) in self.graph


def change_of(row):
    return (row["ligre_change"], row["ligre_id"], row["ligre_new_lemma"], row["ligre_new_pos"], row["ligre_new_gender"],
            row["ligre_variant_of"])


def key_of(row):
    if row["ligre_change"] == LigreChangeKind.ADD_WR.value:
        return ("add-wr", row["ligre_id"], row["ligre_new_lemma"])
    return row["ligre_id"] or (row["ligre_new_lemma"], row["ligre_new_pos"], row["ligre_new_gender"])


def group_changes(rows):
    groups, errors = {}, []
    for where, row in rows:
        if row["ligre_change"] in ("", LigreChangeKind.NONE.value):
            continue
        key = key_of(row)
        group = groups.setdefault(key, {"change": change_of(row), "rows": []})
        if group["change"] != change_of(row):
            errors.append(f"{where}: another row gives LiGre lemma {key} another change")
        group["rows"].append(row)
    if errors:
        raise SystemExit("\n".join(errors))
    return groups


def reason_of(current, new):
    names = ("spelling", "part of speech", "gender")
    wrong = [name for name, old, value in zip(names, current, new, strict=True) if old != value]
    if "part of speech" in wrong and "gender" in wrong:
        wrong.remove("gender")
    return f"wrong {' and '.join(wrong)} in LiGre"


def evidence_of(rows):
    attested = "; ".join(sorted({f"{row['lemma']} as {row['papygreek_pos']}" for row in rows}))
    return f"PapyGreek Treebanks {settings.PAPYGREEK_VERSION} ({settings.PAPYGREEK_DOI}): {attested}"


def group_order(key):
    return (True, key) if isinstance(key, tuple) else (False, int(key))


class CorrectionExport:
    def __init__(self, ligre, submitted_by):
        self.ligre = ligre
        self.submitted_by = submitted_by
        self.rows_by_action = {action: [] for action in ACTION_ORDER}
        self.variants = []
        self.corrected_analyses = {}
        self.id_by_corrected_analysis = {}
        self.already_in_ligre = []
        self.problems = []

    @property
    def rows(self):
        return [row for action in ACTION_ORDER for row in self.rows_by_action[action]]

    def export(self, groups):
        for _key, group in sorted(groups.items(), key=lambda item: group_order(item[0])):
            kind, ligre_id, new_lemma, new_pos, new_gender, variant_of = group["change"]
            rows = group["rows"]
            if kind == LigreChangeKind.ADD.value:
                self.add_lemma((new_lemma, new_pos, new_gender), variant_of, rows)
            elif kind == LigreChangeKind.ADD_WR.value:
                self.add_written_form(ligre_id, new_lemma, rows)
            else:
                self.correct(ligre_id, new_lemma, new_pos, new_gender, rows)
        for variant_of, variant, rows in self.variants:
            self.add_variant(variant_of, variant, rows)

    def add_row(self, action, reason, decision_rows, **values):
        self.rows_by_action[action].append({"action": action, **values, "reason": reason,
                                            "evidence": evidence_of(decision_rows),
                                            "submitted_by": self.submitted_by})

    def current_analysis(self, ligre_id, rows):
        analysis = self.ligre.analysis(ligre_id)
        if analysis is None:
            lemmas = ", ".join(sorted({row["lemma"] for row in rows}))
            self.problems.append(f"LiGre lemma {ligre_id} is deprecated or not in the pinned LiGre dump ({lemmas}); "
                                 f"its change is left out")
        return analysis

    def add_lemma(self, new, variant_of, rows):
        lemma, pos, _gender = new
        existing_id = self.ligre.lemma_with(*new)
        if existing_id:
            self.already_in_ligre.append(f"add {lemma} {pos}")
        else:
            self.add_row("add", "lemma missing from LiGre", rows, **new_values(new))
        if not variant_of:
            return
        if existing_id and self.ligre.are_variants(existing_id, variant_of):
            self.already_in_ligre.append(f"add-variant {variant_of} {lemma}")
        else:
            self.variants.append((variant_of, new, rows))

    def add_written_form(self, ligre_id, written_form, rows):
        if self.ligre.has_written_form(ligre_id, written_form):
            self.already_in_ligre.append(f"add-wr {ligre_id} {written_form}")
            return
        analysis = self.current_analysis(ligre_id, rows)
        if analysis is not None:
            self.add_row("add-wr", "spelling missing from LiGre", rows, **current_values(ligre_id, analysis),
                         new_lemma=written_form)

    def correct(self, ligre_id, new_lemma, new_pos, new_gender, rows):
        if self.ligre.is_replaced(ligre_id):
            self.already_in_ligre.append(f"merge {ligre_id}")
            return
        analysis = self.current_analysis(ligre_id, rows)
        if analysis is None:
            return
        corrected = (new_lemma or analysis[0], new_pos, new_gender)
        current = current_values(ligre_id, analysis)
        kept_id = self.id_by_corrected_analysis.get(corrected)
        if analysis == corrected:
            self.already_in_ligre.append(f"correct {ligre_id} {analysis[0]}")
        elif kept_id:
            self.add_row("merge", f"the same lemma as {kept_id} once both are corrected", rows, **current,
                         replaced_by=kept_id)
            return
        else:
            self.add_row("correct", reason_of(analysis, corrected), rows, **current, **new_values(corrected))
        self.id_by_corrected_analysis.setdefault(corrected, ligre_id)
        self.corrected_analyses[ligre_id] = corrected

    def add_variant(self, variant_of, variant, rows):
        analysis = self.corrected_analyses.get(variant_of) or self.current_analysis(variant_of, rows)
        if analysis is not None:
            self.add_row("add-variant", "another inflected form of the same word, used as lemma", rows,
                         **current_values(variant_of, analysis), **new_values(variant))


def current_values(ligre_id, analysis):
    return {"ligre_id": ligre_id, **dict(zip(("lemma", "pos", "gender"), analysis, strict=True))}


def new_values(analysis):
    return dict(zip(("new_lemma", "new_pos", "new_gender"), analysis, strict=True))


def main():
    arguments = read_arguments()
    graph = Graph()
    graph.parse(arguments.lemma_bank, format="turtle")
    lemma_bank = LemmaBank.from_rows(lemma_rows_from_graph(graph))
    groups = group_changes(complete_decision_rows(decision_rows(arguments.review_dir, lemma_bank), lemma_bank))
    export = CorrectionExport(LigreState(graph), arguments.submitted_by)
    export.export(groups)
    for problem in export.problems:
        print(f"Warning: {problem}", file=sys.stderr)
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    with arguments.output.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, COLUMNS, delimiter="\t", lineterminator="\n", restval="")
        writer.writeheader()
        writer.writerows(export.rows)
    print(f"Wrote {len(export.rows)} LiGre corrections to {arguments.output}: "
          + ", ".join(f"{len(rows)} {action}" for action, rows in export.rows_by_action.items())
          + f"; {len(export.already_in_ligre)} changes are already in the pinned LiGre release and left out")


if __name__ == "__main__":
    main()
