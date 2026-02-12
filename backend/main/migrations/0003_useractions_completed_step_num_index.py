# Этапы хранятся как индекс в STAGES (0..19). Конвертация старых значений, затем IntegerField.

from django.db import migrations, models


def step_value_to_index(apps, schema_editor):
    from main.stages import stage_to_index, old_step_number_to_index
    UserActions = apps.get_model("main", "UserActions")
    for row in UserActions.objects.only("id", "completed_step_num"):
        val = row.completed_step_num
        if val is None:
            idx = 0
        elif isinstance(val, float) and val != int(val):
            idx = stage_to_index(val)
        else:
            idx = old_step_number_to_index(int(val or 0))
        UserActions.objects.filter(pk=row.pk).update(completed_step_num=idx)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('main', '0002_useractions_duration_useractions_ip_address_and_more'),
    ]

    operations = [
        migrations.RunPython(step_value_to_index, noop_reverse),
        migrations.AlterField(
            model_name='useractions',
            name='completed_step_num',
            field=models.IntegerField(),
        ),
    ]
