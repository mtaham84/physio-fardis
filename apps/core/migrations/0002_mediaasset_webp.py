from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="mediaasset",
            name="webp",
            field=models.ImageField(
                blank=True, editable=False, null=True, upload_to="library/webp/"
            ),
        ),
    ]
