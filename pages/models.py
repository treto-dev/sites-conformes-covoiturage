from modelcluster.fields import ParentalKey
from modelcluster.tags import ClusterTaggableManager
from taggit.models import TaggedItemBase
from wagtail.admin.panels import FieldPanel
from wagtail.fields import StreamField

from sites_conformes.core.blocks.core import STREAMFIELD_COMMON_BLOCKS
from sites_conformes.core.models import AbstractContentPage

from .blocks import CsvChartBlock


class ContentPage(AbstractContentPage):
    """Remplace la page de contenu du paquet (SF_CONTENTPAGE_MODEL) pour ajouter le bloc graphique."""

    body = StreamField(
        STREAMFIELD_COMMON_BLOCKS + [("csv_chart", CsvChartBlock())],
        blank=True,
        use_json_field=True,
        collapsed=True,
    )
    tags = ClusterTaggableManager(through="TagContentPage", blank=True)

    content_panels = AbstractContentPage.content_panels + [FieldPanel("tags")]


class TagContentPage(TaggedItemBase):
    content_object = ParentalKey(ContentPage, related_name="contentpage_tags")
