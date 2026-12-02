import csv
import json

from django.core.exceptions import ValidationError
from wagtail import blocks
from wagtail.blocks.struct_block import StructBlockValidationError
from wagtail.documents.blocks import DocumentChooserBlock


def series(lines, x_columns, y_column):
    """Labels and values of a CSV, sorted by label. "2026,1" becomes "2026-01"."""
    points = sorted(
        ("-".join(row[c].zfill(2) if row[c].isdigit() else row[c] for c in x_columns), float(row[y_column]))
        for row in csv.DictReader(lines)
    )
    return [label for label, _ in points], [value for _, value in points]


def read_series(value):
    with value["document"].file.open("rb") as f:
        lines = f.read().decode("utf-8-sig").splitlines()
    return series(lines, [c.strip() for c in value["x"].split(",")], value["y"].strip())


class CsvChartBlock(blocks.StructBlock):
    title = blocks.CharBlock(label="Titre")
    document = DocumentChooserBlock(label="Fichier CSV", help_text="Séparateur virgule, première ligne = en-têtes")
    x = blocks.CharBlock(label="Colonnes des abscisses", help_text="Séparées par des virgules, ex. : year,month")
    y = blocks.CharBlock(label="Colonne des ordonnées", help_text="Valeurs numériques, ex. : journeys")

    class Meta:
        icon = "table"
        label = "Graphique depuis un CSV"
        template = "pages/blocks/csv_chart.html"

    def clean(self, value):
        value = super().clean(value)
        try:
            read_series(value)
        except KeyError as e:
            raise StructBlockValidationError({"x": ValidationError(f"Colonne absente du fichier : {e}")})
        except (ValueError, UnicodeDecodeError) as e:
            raise StructBlockValidationError({"y": ValidationError(f"Fichier ou valeur illisible : {e}")})
        return value

    def get_context(self, value, parent_context=None):
        context = super().get_context(value, parent_context)
        labels, values = read_series(value)  # ponytail: CSV re-read on every render, cache it if files grow
        context["x"] = json.dumps([labels])
        context["y"] = json.dumps([values])
        context["name"] = json.dumps([value["y"]])
        return context
