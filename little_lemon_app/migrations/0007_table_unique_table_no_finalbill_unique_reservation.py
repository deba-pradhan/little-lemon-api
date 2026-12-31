from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("little_lemon_app", "0006_reservationtable_billing_reservationtable_total_bill"),
    ]

    operations = [
        migrations.AlterField(
            model_name="table",
            name="table_no",
            field=models.SmallIntegerField(unique=True),
        ),
        migrations.AddConstraint(
            model_name="finalbill",
            constraint=models.UniqueConstraint(
                fields=("user",),
                name="unique_final_bill_per_reservation",
            ),
        ),
    ]
