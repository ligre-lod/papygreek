import argparse
import csv
import gzip
import sys
from pathlib import Path

from pyoxigraph import RdfFormat, Store


def read_arguments():
    parser = argparse.ArgumentParser(description="Run a SPARQL query on Turtle files.")
    parser.add_argument("query", type=Path, help="a .rq file, e.g. queries/examples/01_documents_and_coverage.rq")
    parser.add_argument("--data", type=Path, nargs="+", required=True, help="the Turtle files to query")
    parser.add_argument("--output", type=Path, help="also write the results to this CSV file")
    return parser.parse_args()


def open_turtle(path):
    return gzip.open(path, "rb") if path.suffix == ".gz" else path.open("rb")


def load_store(paths):
    store = Store()
    for path in paths:
        with open_turtle(path) as turtle:
            store.load(turtle, format=RdfFormat.TURTLE)
    return store


def run_query(store, query):
    solutions = store.query(query)
    variables = [variable.value for variable in solutions.variables]
    rows = [["" if solution[variable] is None else solution[variable].value for variable in variables]
            for solution in solutions]
    return variables, rows


def main():
    arguments = read_arguments()
    variables, rows = run_query(load_store(arguments.data), arguments.query.read_text(encoding="utf-8"))
    csv.writer(sys.stdout, delimiter="\t").writerows([variables, *rows])
    if arguments.output:
        with arguments.output.open("w", newline="", encoding="utf-8") as output_file:
            csv.writer(output_file).writerows([variables, *rows])


if __name__ == "__main__":
    main()
