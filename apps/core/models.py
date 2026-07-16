from django.db import models


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class CollegeScopedModel(TimeStampedModel):
    college = models.ForeignKey(
        "colleges.College",
        on_delete=models.PROTECT,
        related_name="%(app_label)s_%(class)s_items",
    )

    class Meta:
        abstract = True
