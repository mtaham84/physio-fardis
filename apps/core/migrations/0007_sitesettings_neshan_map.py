from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0006_merge_20260812_2305'),
    ]

    operations = [
        migrations.AlterField(
            model_name='sitesettings',
            name='google_maps_embed_url',
            field=models.URLField(blank=True, help_text="Embed URL for the first map (e.g. Balad). Despite the field name, any provider's embed URL works here."),
        ),
        migrations.AddField(
            model_name='sitesettings',
            name='neshan_map_embed_url',
            field=models.URLField(blank=True, help_text='Embed URL for a second map (e.g. Neshan).'),
        ),
    ]
