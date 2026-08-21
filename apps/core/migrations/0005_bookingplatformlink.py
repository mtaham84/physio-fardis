from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_sociallink_icon_image'),
    ]

    operations = [
        migrations.CreateModel(
            name='BookingPlatformLink',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(help_text='e.g. همگام, پزشکان خوب', max_length=100)),
                ('url', models.URLField()),
                ('order', models.PositiveIntegerField(default=0)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'ordering': ['order'],
                'verbose_name': 'Booking Platform Link',
                'verbose_name_plural': 'Booking Platform Links',
            },
        ),
    ]
